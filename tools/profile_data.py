"""Offline data profiler for catalogue.csv and dev.jsonl.

Prints categories, colours, brands, sizes, price range, tag counts, and the most
frequent correction / late-constraint phrasings, and writes the report to
docs/data_profile.txt.
"""
from collections import Counter
import csv
import json
from pathlib import Path
import re
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent

CONFIG = {
    "catalogue_path": ROOT / "catalogue.csv",
    "dev_path": ROOT / "dev.jsonl",
    "output_path": ROOT / "docs" / "data_profile.txt",
    "top_phrasings": 25,
    "correction_markers": [
        "no wait",
        "no, wait",
        "wait no",
        "actually",
        "sorry",
        "oops",
        "i mean",
        "change that to",
        "rather",
        "nahi",
        "matlab",
        "no",
    ],
    "late_markers": [
        "oh, and",
        "oh and",
        "and in",
        "and from",
        "also,",
        "also",
        "make sure",
        "one more thing",
        "and make sure",
        "and like",
    ],
}


def load_catalogue(path: Path) -> List[Dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def load_dev(path: Path) -> List[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def extract_marker_windows(
    requests: List[dict], tag: str, markers: List[str], window_words: int = 4
) -> Counter:
    counts = Counter()
    sorted_markers = sorted(markers, key=len, reverse=True)
    pattern = re.compile(
        r"\b(" + "|".join(re.escape(m) for m in sorted_markers) + r")\b",
        re.IGNORECASE,
    )
    for req in requests:
        if tag not in req.get("tags", []):
            continue
        text = req["text"]
        matched = False
        for m in pattern.finditer(text):
            matched = True
            start = max(0, m.start() - 20)
            end = min(len(text), m.end() + 30)
            snippet = text[start:end].strip()
            marker_norm = m.group(1).lower()
            counts[marker_norm] += 1
        if not matched:
            counts["<no-known-marker>"] += 1
    return counts


def extract_context_ngrams(
    requests: List[dict], tag: str, markers: List[str]
) -> List[Tuple[str, int]]:
    phrases = Counter()
    sorted_markers = sorted(markers, key=len, reverse=True)
    pattern = re.compile(
        r"(?:\b\w+\b[,\s]+){0,1}\b(?:"
        + "|".join(re.escape(m) for m in sorted_markers)
        + r")[,\s]+(?:\b\w+\b[,\s]*){1,3}",
        re.IGNORECASE,
    )
    for req in requests:
        if tag not in req.get("tags", []):
            continue
        for m in pattern.finditer(req["text"]):
            phrase = " ".join(m.group(0).lower().split())
            phrases[phrase] += 1
    return phrases.most_common(CONFIG["top_phrasings"])


def build_profile() -> str:
    cat = load_catalogue(CONFIG["catalogue_path"])
    dev = load_dev(CONFIG["dev_path"])

    categories = Counter(r["category"] for r in cat if r["category"])
    colours = Counter(r["colour"] for r in cat if r["colour"])
    brands = Counter(r["brand"] for r in cat if r["brand"])
    sizes = Counter(r["size"] for r in cat if r["size"])
    prices = [int(r["price"]) for r in cat]

    tag_counts = Counter()
    for req in dev:
        tags = req.get("tags", [])
        if not tags:
            tag_counts["plain"] += 1
        else:
            for t in tags:
                tag_counts[t] += 1

    word_lengths = [len(req["words"]) for req in dev]

    lines: List[str] = []
    lines.append("=== CATALOGUE PROFILE ===")
    lines.append(f"Total rows: {len(cat)}")
    lines.append(f"Price range: {min(prices)} - {max(prices)} INR (median {sorted(prices)[len(prices)//2]})")
    lines.append(f"Categories ({len(categories)}): " + ", ".join(f"{k} ({v})" for k, v in sorted(categories.items())))
    lines.append(f"Colours ({len(colours)}): " + ", ".join(f"{k} ({v})" for k, v in sorted(colours.items())))
    lines.append(f"Brands ({len(brands)}): " + ", ".join(f"{k} ({v})" for k, v in sorted(brands.items())))
    lines.append(f"Sizes ({len(sizes)}): " + ", ".join(f"{k} ({v})" for k, v in sorted(sizes.items())))

    lines.append("")
    lines.append("=== DEV SET PROFILE ===")
    lines.append(f"Total requests: {len(dev)}")
    lines.append(
        f"Word count per request: min={min(word_lengths)}, max={max(word_lengths)}, "
        f"avg={sum(word_lengths)/len(word_lengths):.2f}"
    )
    lines.append("Tag counts: " + ", ".join(f"{k}={v}" for k, v in sorted(tag_counts.items())))

    corr_markers = extract_marker_windows(dev, "correction", CONFIG["correction_markers"])
    lines.append("")
    lines.append("Top correction markers (in tag='correction'):")
    for k, v in corr_markers.most_common(CONFIG["top_phrasings"]):
        lines.append(f"  {k!r}: {v}")

    corr_phrases = extract_context_ngrams(dev, "correction", CONFIG["correction_markers"])
    lines.append("Top correction context phrases:")
    for phrase, cnt in corr_phrases:
        lines.append(f"  {cnt:3d}  {phrase}")

    late_markers = extract_marker_windows(dev, "late_constraint", CONFIG["late_markers"])
    lines.append("")
    lines.append("Top late-constraint markers (in tag='late_constraint'):")
    for k, v in late_markers.most_common(CONFIG["top_phrasings"]):
        lines.append(f"  {k!r}: {v}")

    late_phrases = extract_context_ngrams(dev, "late_constraint", CONFIG["late_markers"])
    lines.append("Top late-constraint context phrases:")
    for phrase, cnt in late_phrases:
        lines.append(f"  {cnt:3d}  {phrase}")

    return "\n".join(lines) + "\n"


def main() -> None:
    report = build_profile()
    out_path = CONFIG["output_path"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report, encoding="utf-8")
    print(report, end="")


if __name__ == "__main__":
    main()
