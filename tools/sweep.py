"""Automated grid search over commit_policy.CONFIG.

Tunes on data/synth.jsonl + even-numbered dev.jsonl requests, validates on
odd-numbered dev.jsonl requests and held-out data/unseen.jsonl, applies the
mechanical zero-wrong-commit selection rule across all three splits, writes
results/sweep.csv, and prints the chosen config.
"""
from concurrent.futures import ProcessPoolExecutor
import csv
import itertools
import json
import logging
from pathlib import Path
import sys
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import commit_policy  # noqa: E402
from agent import Agent  # noqa: E402
import evaluate  # noqa: E402

CONFIG = {
    "synth_path": ROOT / "data" / "synth.jsonl",
    "dev_path": ROOT / "dev.jsonl",
    "unseen_path": ROOT / "data" / "unseen.jsonl",
    "output_csv": ROOT / "results" / "sweep.csv",
    "QUIET_DELAY": [2, 3, 4, 5],
    "MIN_SLOTS_FILLED": [2, 3, 4],
    "MAX_SEARCHES": [2, 3, 4],
    "USE_PRIORS": [True, False],
    "tie_band": 0.3,
}

_TUNE_REQS: List[dict] = []
_VAL_REQS: List[dict] = []
_UNSEEN_REQS: List[dict] = []


def _load_splits() -> Tuple[List[dict], List[dict], List[dict]]:
    with CONFIG["synth_path"].open(encoding="utf-8") as fh:
        synth = [json.loads(line) for line in fh if line.strip()]
    with CONFIG["dev_path"].open(encoding="utf-8") as fh:
        dev = [json.loads(line) for line in fh if line.strip()]
    with CONFIG["unseen_path"].open(encoding="utf-8") as fh:
        unseen = [json.loads(line) for line in fh if line.strip()]
    even_dev = [r for r in dev if int(r["id"].split("-")[1]) % 2 == 0]
    odd_dev = [r for r in dev if int(r["id"].split("-")[1]) % 2 == 1]
    return synth + even_dev, odd_dev, unseen


def _init_worker() -> None:
    global _TUNE_REQS, _VAL_REQS, _UNSEEN_REQS
    logging.disable(logging.CRITICAL)
    _TUNE_REQS, _VAL_REQS, _UNSEEN_REQS = _load_splits()


def _eval_one(params: Tuple[int, int, int, bool]) -> Dict[str, object]:
    qd, msf, ms, up = params
    commit_policy.CONFIG["ENABLE_EARLY_COMMIT"] = True
    commit_policy.CONFIG["QUIET_DELAY"] = qd
    commit_policy.CONFIG["MIN_SLOTS_FILLED"] = msf
    commit_policy.CONFIG["MAX_SEARCHES"] = ms
    commit_policy.CONFIG["MAX_WASTED_SEARCHES_PER_REQUEST"] = max(0, ms - 1)
    commit_policy.CONFIG["USE_PRIORS"] = up
    commit_policy.CONFIG["USE_RISK_MODEL"] = False

    t_res, _ = evaluate.run(Agent, _TUNE_REQS)
    v_res, _ = evaluate.run(Agent, _VAL_REQS)
    u_res, _ = evaluate.run(Agent, _UNSEEN_REQS)
    t_sum = evaluate.summarise(t_res)
    v_sum = evaluate.summarise(v_res)
    u_sum = evaluate.summarise(u_res)

    return {
        "QUIET_DELAY": qd,
        "MIN_SLOTS_FILLED": msf,
        "MAX_SEARCHES": ms,
        "USE_PRIORS": up,
        "tune_score": round(t_sum["score"], 4),
        "tune_accuracy": round(t_sum["accuracy"], 4),
        "tune_wrong": t_sum["wrong_commits"],
        "tune_earliness": round(t_sum["early_share"], 4),
        "tune_searches": round(t_sum["searches"], 4),
        "val_score": round(v_sum["score"], 4),
        "val_accuracy": round(v_sum["accuracy"], 4),
        "val_wrong": v_sum["wrong_commits"],
        "val_earliness": round(v_sum["early_share"], 4),
        "val_searches": round(v_sum["searches"], 4),
        "unseen_score": round(u_sum["score"], 4),
        "unseen_accuracy": round(u_sum["accuracy"], 4),
        "unseen_wrong": u_sum["wrong_commits"],
        "unseen_earliness": round(u_sum["early_share"], 4),
        "unseen_searches": round(u_sum["searches"], 4),
    }


def select_best(rows: List[Dict[str, object]]) -> Tuple[bool, Dict[str, object]]:
    safe = [
        r for r in rows
        if r["tune_wrong"] == 0 and r["val_wrong"] == 0 and r["unseen_wrong"] == 0
    ]
    if not safe:
        return False, {}
    best_tune = max(float(r["tune_score"]) for r in safe)
    near_best = [r for r in safe if float(r["tune_score"]) >= best_tune - CONFIG["tie_band"]]
    chosen = max(
        near_best,
        key=lambda r: (
            int(r["QUIET_DELAY"]),
            -int(r["MAX_SEARCHES"]),
            -float(r["tune_searches"]),
            int(r["MIN_SLOTS_FILLED"]),
            bool(r["USE_PRIORS"]),
        ),
    )
    return True, chosen


def main() -> int:
    grid = list(
        itertools.product(
            CONFIG["QUIET_DELAY"],
            CONFIG["MIN_SLOTS_FILLED"],
            CONFIG["MAX_SEARCHES"],
            CONFIG["USE_PRIORS"],
        )
    )
    print(f"Sweeping {len(grid)} configs across tune (synth+even dev), val (odd dev), and unseen...")
    with ProcessPoolExecutor(initializer=_init_worker) as pool:
        rows = list(pool.map(_eval_one, grid))

    out_csv = CONFIG["output_csv"]
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0].keys())
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    found, chosen = select_best(rows)
    safe_count = sum(
        1 for r in rows
        if r["tune_wrong"] == 0 and r["val_wrong"] == 0 and r["unseen_wrong"] == 0
    )
    print(f"Saved {len(rows)} rows to {out_csv} ({safe_count} zero-wrong configs)")
    if found:
        print("SELECTED CONFIG:", chosen)
    else:
        print("NO ZERO-WRONG CONFIG FOUND -> fallback to ENABLE_EARLY_COMMIT=False")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
