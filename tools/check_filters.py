"""Offline filter accuracy check against dev.jsonl.

Replays every dev request word-by-word through parsing.Tracker and reports
overall accuracy, per-slot accuracy, per-tag accuracy, and the first 20 failures.
"""
import json
from pathlib import Path
import sys
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from parsing import Tracker  # noqa: E402

CONFIG = {
    "dev_path": ROOT / "dev.jsonl",
    "slot_keys": ("category", "colour", "size", "brand", "max_price"),
    "max_failures_printed": 20,
}


def load_dev(path: Path) -> List[dict]:
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def values_match(got, gold) -> bool:
    if got is None and gold is None:
        return True
    if got is None or gold is None:
        return False
    if isinstance(gold, int):
        return got == gold
    return str(got).lower() == str(gold).lower()


def main() -> int:
    requests = load_dev(CONFIG["dev_path"])
    slot_keys = CONFIG["slot_keys"]

    exact_all = 0
    slot_hits: Dict[str, int] = {k: 0 for k in slot_keys}
    tag_stats: Dict[str, List[int]] = {}
    failures: List[dict] = []

    for req in requests:
        tracker = Tracker()
        for word in req["words"]:
            tracker.update(word)
        state = tracker.finalize()
        pred = {k: state["slots"][k][0] for k in slot_keys}
        gold = req["filters"]

        row_ok = True
        for k in slot_keys:
            if values_match(pred[k], gold.get(k)):
                slot_hits[k] += 1
            else:
                row_ok = False

        if row_ok:
            exact_all += 1
        elif len(failures) < CONFIG["max_failures_printed"]:
            failures.append({
                "id": req["id"],
                "tags": req.get("tags", []),
                "text": req["text"],
                "pred": pred,
                "gold": gold,
            })

        tags = req.get("tags") or ["plain"]
        for t in tags:
            if t not in tag_stats:
                tag_stats[t] = [0, 0]
            tag_stats[t][1] += 1
            if row_ok:
                tag_stats[t][0] += 1

    n = len(requests)
    print(f"Requests: {n}")
    print(f"Overall exact-5-slot accuracy: {exact_all}/{n} = {exact_all / n:.4f}")
    print("\nPer-slot accuracy:")
    for k in slot_keys:
        print(f"  {k:10s} {slot_hits[k]:3d}/{n} = {slot_hits[k] / n:.4f}")

    print("\nPer-tag exact-5-slot accuracy:")
    for t in sorted(tag_stats.keys()):
        hits, tot = tag_stats[t]
        print(f"  {t:17s} {hits:3d}/{tot:<3d} = {hits / tot:.4f}")

    if failures:
        print(f"\nFirst {len(failures)} failures:")
        for f in failures:
            diffs = {
                k: (f["pred"][k], f["gold"].get(k))
                for k in slot_keys
                if not values_match(f["pred"][k], f["gold"].get(k))
            }
            print(f"  [{f['id']}] tags={f['tags']} | {f['text']}")
            print(f"    diffs (pred, gold): {diffs}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
