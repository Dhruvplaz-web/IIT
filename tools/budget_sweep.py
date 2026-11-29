"""Evaluate score, wrong commits, and searches across MAX_WASTED_SEARCHES_PER_REQUEST budgets."""
import json
import logging
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent import Agent  # noqa: E402
import commit_policy  # noqa: E402
import evaluate  # noqa: E402

CONFIG = {
    "budgets": [0, 1, 2, 3, 5],
    "dev_path": ROOT / "dev.jsonl",
    "unseen_path": ROOT / "data" / "unseen.jsonl",
}


def load_jsonl(path: Path):
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def run_budget(requests, budget: int, gate_on: bool, quiet_delay: int) -> dict:
    commit_policy.CONFIG["ENABLE_EARLY_COMMIT"] = gate_on
    commit_policy.CONFIG["QUIET_DELAY"] = quiet_delay
    commit_policy.CONFIG["MAX_WASTED_SEARCHES_PER_REQUEST"] = budget
    commit_policy.CONFIG["MAX_SEARCHES"] = budget + 1
    res, _ = evaluate.run(Agent, requests)
    return evaluate.summarise(res)


def main() -> int:
    logging.disable(logging.CRITICAL)
    dev = load_jsonl(CONFIG["dev_path"])
    unseen = load_jsonl(CONFIG["unseen_path"])

    orig = dict(commit_policy.CONFIG)
    try:
        for mode_label, gate_on, qd in [
            ("safe_default (gate OFF)", False, orig["QUIET_DELAY"]),
            ("gate_preview (gate ON, QUIET_DELAY=3)", True, 3),
        ]:
            print(f"\n=== {mode_label} ===")
            print(f"{'budget':>6} | {'dev_score':>9} {'dev_wrong':>9} {'dev_srch':>8} | {'uns_score':>9} {'uns_wrong':>9} {'uns_srch':>8}")
            for b in CONFIG["budgets"]:
                ds = run_budget(dev, b, gate_on, qd)
                us = run_budget(unseen, b, gate_on, qd)
                print(
                    f"{b:6d} | {ds['score']:9.2f} {ds['wrong_commits']:9d} {ds['searches']:8.2f} | "
                    f"{us['score']:9.2f} {us['wrong_commits']:9d} {us['searches']:8.2f}"
                )
    finally:
        commit_policy.CONFIG.clear()
        commit_policy.CONFIG.update(orig)
        logging.disable(logging.NOTSET)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
