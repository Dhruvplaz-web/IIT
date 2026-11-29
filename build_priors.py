"""Offline prior counter for catalogue.csv.

Computes how many catalogue rows match every non-empty combination of
(category, colour, size, brand) and writes the counts to priors.json.
Never stores product IDs or dev/test data.
"""
from collections import Counter
import csv
from itertools import combinations
import json
from pathlib import Path
from typing import Dict, Tuple

ROOT = Path(__file__).resolve().parent

CONFIG = {
    "catalogue_path": ROOT / "catalogue.csv",
    "output_path": ROOT / "priors.json",
    "fields": ("category", "colour", "size", "brand"),
}


def make_prior_key(filters: Dict[str, object]) -> str:
    """Canonical string key for a subset of (category, colour, size, brand)."""
    parts = []
    for k in CONFIG["fields"]:
        val = filters.get(k)
        if val is not None and str(val).strip() != "":
            parts.append(f"{k}={str(val).strip().lower()}")
    return "|".join(parts)


def build_priors() -> Dict[str, int]:
    counts: Counter = Counter()
    fields = CONFIG["fields"]
    with CONFIG["catalogue_path"].open(newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            present: Tuple[Tuple[str, str], ...] = tuple(
                (k, row[k].strip().lower())
                for k in fields
                if row[k].strip() != ""
            )
            for r in range(1, len(present) + 1):
                for subset in combinations(present, r):
                    key = "|".join(f"{k}={v}" for k, v in subset)
                    counts[key] += 1
    return dict(sorted(counts.items()))


def main() -> None:
    priors = build_priors()
    CONFIG["output_path"].write_text(
        json.dumps(priors, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    ones = sum(1 for v in priors.values() if v == 1)
    print(f"Generated {CONFIG['output_path']} ({len(priors)} keys, {ones} unique combinations)")


if __name__ == "__main__":
    main()
