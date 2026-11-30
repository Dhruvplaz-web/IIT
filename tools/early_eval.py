"""Evaluate Agent through evaluate.py's scoring with CONFIG overrides and run grid search.

Usage:
    python tools/early_eval.py --calibrate
    python tools/early_eval.py --grid
    python tools/early_eval.py --override "{\"ENABLE_EARLY_COMMIT\": true, \"QUIET_DELAY\": 2}" --data dev.jsonl --out results/early/dev_qd2.csv
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import itertools
import json
import logging
from pathlib import Path
import statistics
import sys
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent import Agent  # noqa: E402
import commit_policy  # noqa: E402
import evaluate  # noqa: E402
import parsing  # noqa: E402

OUT_DIR = ROOT / "results" / "early"

_SPLITS: Dict[str, List[dict]] = {}


def load_jsonl(path: Path) -> List[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def load_all_splits() -> Dict[str, List[dict]]:
    dev = load_jsonl(ROOT / "dev.jsonl")
    synth = load_jsonl(ROOT / "data" / "synth.jsonl")
    unseen = load_jsonl(ROOT / "data" / "unseen.jsonl")
    holdout = load_jsonl(ROOT / "data" / "holdout.jsonl")
    locked = load_jsonl(ROOT / "data" / "locked_human.jsonl")

    dev_even = [r for r in dev if int(r["id"].split("-")[1]) % 2 == 0]
    dev_odd = [r for r in dev if int(r["id"].split("-")[1]) % 2 == 1]
    splits: Dict[str, List[dict]] = {
        "dev": dev,
        "synth": synth,
        "tune": synth + dev_even,
        "validate": dev_odd,
        "unseen": unseen,
        "holdout": holdout,
        "heldout": unseen + holdout,
    }
    if locked:
        splits["locked"] = locked
    return splits


def apply_overrides(
    policy_overrides: Optional[Dict[str, object]] = None,
    parsing_overrides: Optional[Dict[str, object]] = None,
) -> Tuple[dict, dict]:
    saved_policy = dict(commit_policy.CONFIG)
    saved_parsing = dict(parsing.CONFIG)
    if policy_overrides:
        commit_policy.CONFIG.update(policy_overrides)
        if "MAX_SEARCHES" in policy_overrides and "MAX_WASTED_SEARCHES_PER_REQUEST" not in policy_overrides:
            commit_policy.CONFIG["MAX_WASTED_SEARCHES_PER_REQUEST"] = max(
                0, int(policy_overrides["MAX_SEARCHES"]) - 1
            )
    if parsing_overrides:
        parsing.CONFIG.update(parsing_overrides)
    return saved_policy, saved_parsing


def restore_configs(saved_policy: dict, saved_parsing: dict) -> None:
    commit_policy.CONFIG.clear()
    commit_policy.CONFIG.update(saved_policy)
    parsing.CONFIG.clear()
    parsing.CONFIG.update(saved_parsing)


def evaluate_requests(
    requests: List[dict],
    policy_overrides: Optional[Dict[str, object]] = None,
    parsing_overrides: Optional[Dict[str, object]] = None,
    out_csv: Optional[Path] = None,
) -> Tuple[dict, List[dict]]:
    """Run real Agent via evaluate.run with temporary CONFIG overrides."""
    saved_policy, saved_parsing = apply_overrides(policy_overrides, parsing_overrides)
    logging.disable(logging.CRITICAL)
    try:
        results, per_word = evaluate.run(Agent, requests)
    finally:
        logging.disable(logging.NOTSET)
        restore_configs(saved_policy, saved_parsing)

    summary = evaluate.summarise(results)
    ms_sorted = sorted(p * 1000.0 for p in per_word) if per_word else [0.0]
    summary["mean_ms_word"] = statistics.mean(ms_sorted)
    summary["p95_ms_word"] = ms_sorted[int(0.95 * (len(ms_sorted) - 1))]

    if out_csv is not None:
        write_per_request_csv(results, out_csv)

    return summary, results


def write_per_request_csv(results: List[dict], out_csv: Path) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "id",
        "tags",
        "n",
        "score",
        "wrong",
        "commit_index",
        "correct",
        "final",
        "target",
        "early_words",
        "searches",
    ]
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            commits = r.get("commits") or []
            commit_idx = commits[0][0] if commits else ""
            writer.writerow({
                "id": r["id"],
                "tags": "|".join(r.get("tags") or []),
                "n": r["words"],
                "score": f"{100.0 * r['score']:.6f}",
                "wrong": r["wrong_commits"],
                "commit_index": commit_idx,
                "correct": int(bool(r["correct"])),
                "final": r["final"] or "",
                "target": r["target"],
                "early_words": r["early_words"],
                "searches": r["searches"],
            })


def calibrate() -> int:
    splits = load_all_splits()
    dev = splits["dev"]
    s_off, _ = evaluate_requests(
        dev, {"ENABLE_EARLY_COMMIT": False}, out_csv=OUT_DIR / "cal_dev_off.csv"
    )
    s_qd2, _ = evaluate_requests(
        dev,
        {"ENABLE_EARLY_COMMIT": True, "QUIET_DELAY": 2, "MIN_SLOTS_FILLED": 3, "MAX_SEARCHES": 3, "USE_PRIORS": True},
        out_csv=OUT_DIR / "cal_dev_qd2.csv",
    )
    print(f"CALIBRATE dev OFF : score={s_off['score']:.2f} acc={s_off['accuracy']:.3f} wrong={s_off['wrong_commits']}")
    print(f"CALIBRATE dev QD=2: score={s_qd2['score']:.2f} acc={s_qd2['accuracy']:.3f} wrong={s_qd2['wrong_commits']}")
    assert abs(s_off["score"] - 40.00) < 0.01, f"OFF score mismatch: {s_off['score']}"
    # Phase 1c keys search_cache on (query_tokens, filters), which adds ~0.013 wasted-search diff (~42.50 vs pre-1c 42.52)
    assert abs(s_qd2["score"] - 42.52) < 0.05, f"QD=2 score mismatch: {s_qd2['score']}"
    print("Calibration passed.")
    return 0


def _init_worker() -> None:
    global _SPLITS
    logging.disable(logging.CRITICAL)
    _SPLITS = load_all_splits()


def _grid_worker(params: Tuple[int, int, int, bool, float]) -> dict:
    qd, msf, ms, up, mc = params
    ov = {
        "ENABLE_EARLY_COMMIT": True,
        "QUIET_DELAY": qd,
        "MIN_SLOTS_FILLED": msf,
        "MAX_SEARCHES": ms,
        "USE_PRIORS": up,
        "MIN_CONFIDENCE": mc,
    }
    row: Dict[str, object] = {
        "QUIET_DELAY": qd,
        "MIN_SLOTS_FILLED": msf,
        "MAX_SEARCHES": ms,
        "USE_PRIORS": up,
        "MIN_CONFIDENCE": mc,
    }
    for name in ("tune", "validate", "heldout", "unseen", "holdout", "dev", "synth"):
        s, _ = evaluate_requests(_SPLITS[name], ov)
        row[f"{name}_score"] = round(s["score"], 4)
        row[f"{name}_acc"] = round(s["accuracy"], 4)
        row[f"{name}_wrong"] = int(s["wrong_commits"])
        row[f"{name}_early"] = round(s["early_share"], 4)
        row[f"{name}_searches"] = round(s["searches"], 4)
        row[f"{name}_p95_ms"] = round(s["p95_ms_word"], 4)
    if "locked" in _SPLITS:
        s, _ = evaluate_requests(_SPLITS["locked"], ov)
        row["locked_score"] = round(s["score"], 4)
        row["locked_acc"] = round(s["accuracy"], 4)
        row["locked_wrong"] = int(s["wrong_commits"])
        row["locked_early"] = round(s["early_share"], 4)
        row["locked_searches"] = round(s["searches"], 4)
    return row


def select_grid_winner(rows: List[dict], tie_band: float = 0.15) -> dict:
    """Select strictly on TUNE: within tie_band of best tune_score, fewest wrong, largest QUIET_DELAY."""
    best_tune = max(float(r["tune_score"]) for r in rows)
    near_best = [r for r in rows if float(r["tune_score"]) >= best_tune - tie_band]
    return min(
        near_best,
        key=lambda r: (
            int(r["tune_wrong"]),
            -int(r["QUIET_DELAY"]),
            -float(r["tune_score"]),
            int(r["MAX_SEARCHES"]),
            int(r["MIN_SLOTS_FILLED"]),
        ),
    )


def run_grid() -> int:
    grid = list(
        itertools.product(
            [1, 2, 3],       # QUIET_DELAY
            [2, 3, 4],       # MIN_SLOTS_FILLED
            [3, 4],          # MAX_SEARCHES
            [True, False],   # USE_PRIORS
            [0.85, 0.90],    # MIN_CONFIDENCE
        )
    )
    print(f"Running {len(grid)} grid configs across splits...")
    with ProcessPoolExecutor(initializer=_init_worker) as pool:
        rows = list(pool.map(_grid_worker, grid))

    out_csv = OUT_DIR / "grid.csv"
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    winner = select_grid_winner(rows, tie_band=0.15)
    print(f"Saved {len(rows)} rows to {out_csv}")
    print("TUNE-SELECTED WINNER:", json.dumps(winner))
    print("\nTop 8 on TUNE:")
    for r in sorted(rows, key=lambda x: (-float(x["tune_score"]), int(x["tune_wrong"])))[:8]:
        print(
            f"  QD={r['QUIET_DELAY']} MSF={r['MIN_SLOTS_FILLED']} MS={r['MAX_SEARCHES']} "
            f"PR={r['USE_PRIORS']} MC={r['MIN_CONFIDENCE']} | "
            f"TUNE {r['tune_score']:.2f} ({r['tune_wrong']}w) | "
            f"VAL {r['validate_score']:.2f} ({r['validate_wrong']}w) | "
            f"HELDOUT {r['heldout_score']:.2f} ({r['heldout_wrong']}w)"
        )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--calibrate", action="store_true")
    ap.add_argument("--grid", action="store_true")
    ap.add_argument("--data", default="dev.jsonl")
    ap.add_argument("--override", default="{}")
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    if args.calibrate:
        return calibrate()
    if args.grid:
        return run_grid()

    reqs = load_jsonl((ROOT / args.data).resolve() if not Path(args.data).is_absolute() else Path(args.data))
    ov = json.loads(args.override)
    out_path = Path(args.out) if args.out else None
    s, _ = evaluate_requests(reqs, ov, out_csv=out_path)
    print(json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in s.items()}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
