"""Paired bootstrap 95% CI and Phase 5 acceptance-rule checker."""
import json
from pathlib import Path
import random
import statistics
import sys
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import tools.early_eval as ee  # noqa: E402


def paired_bootstrap_ci(
    scores_a: List[float],
    scores_b: List[float],
    seed: int = 42,
    resamples: int = 1000,
) -> Tuple[float, float, float]:
    """Return (mean_diff, ci_low, ci_high) for paired differences (b - a) in SCORE points (0..100 scale)."""
    assert len(scores_a) == len(scores_b) and len(scores_a) > 0
    diffs = [100.0 * (b - a) for a, b in zip(scores_a, scores_b)]
    n = len(diffs)
    mean_diff = sum(diffs) / n
    rng = random.Random(seed)
    boot_means: List[float] = []
    for _ in range(resamples):
        total = 0.0
        for _ in range(n):
            total += diffs[rng.randrange(n)]
        boot_means.append(total / n)
    boot_means.sort()
    low = boot_means[int(0.025 * resamples)]
    high = boot_means[min(resamples - 1, int(0.975 * resamples))]
    return mean_diff, low, high


def check_phase5_acceptance(candidate_policy_override: Dict[str, object]) -> Tuple[bool, dict]:
    """Apply Phase 5 acceptance criteria ONCE to candidate_policy_override vs OFF."""
    splits = ee.load_all_splits()
    off_ov = {"ENABLE_EARLY_COMMIT": False}

    eval_sets = ["validate", "unseen", "holdout", "synth", "dev"]
    if "locked" in splits:
        eval_sets.append("locked")

    off_res: Dict[str, Tuple[dict, List[dict]]] = {}
    cand_res: Dict[str, Tuple[dict, List[dict]]] = {}
    for name in eval_sets:
        off_res[name] = ee.evaluate_requests(splits[name], policy_overrides=off_ov)
        cand_res[name] = ee.evaluate_requests(splits[name], policy_overrides=candidate_policy_override)

    pooled_names = ["validate", "unseen", "holdout"] + (["locked"] if "locked" in splits else [])
    off_rows = [r for n in pooled_names for r in off_res[n][1]]
    cand_rows = [r for n in pooled_names for r in cand_res[n][1]]

    mean_gain, ci_low, ci_high = paired_bootstrap_ci(
        [r["score"] for r in off_rows],
        [r["score"] for r in cand_rows],
        seed=42,
        resamples=1000,
    )
    pooled_n = len(cand_rows)
    pooled_wrong = sum(int(r["wrong_commits"]) for r in cand_rows)
    pooled_wrong_rate = pooled_wrong / pooled_n if pooled_n else 0.0
    pooled_off_searches = sum(float(r["searches"]) for r in off_rows) / pooled_n
    pooled_cand_searches = sum(float(r["searches"]) for r in cand_rows) / pooled_n
    max_commits_req = max(
        (len(r.get("commits") or []) for n in eval_sets for r in cand_res[n][1]),
        default=0,
    )
    max_p95_ms = max(cand_res[n][0]["p95_ms_word"] for n in eval_sets)

    gains: Dict[str, Tuple[float, float, float]] = {}
    for n in eval_sets:
        mg, cl, ch = paired_bootstrap_ci(
            [r["score"] for r in off_res[n][1]],
            [r["score"] for r in cand_res[n][1]],
            seed=42,
            resamples=1000,
        )
        gains[n] = (mg, cl, ch)

    checks = {
        "1_pooled_gain_ge_0.5": mean_gain >= 0.5,
        "1_pooled_ci_low_gt_0": ci_low > 0.0,
        "2_pooled_wrong_rate_le_1pct": pooled_wrong_rate <= 0.01,
        "3_validate_gain_ge_0": gains["validate"][0] >= 0.0,
        "3_unseen_gain_ge_0": gains["unseen"][0] >= 0.0,
        "3_holdout_gain_ge_0": gains["holdout"][0] >= 0.0,
        "3_locked_gain_ge_0": gains["locked"][0] >= 0.0 if "locked" in gains else True,
        "4_synth_gain_ge_0": gains["synth"][0] >= 0.0,
        "5_searches_le_off_plus_0.25": pooled_cand_searches <= pooled_off_searches + 0.25,
        "5_holdout_searches_le_off_plus_0.25": cand_res["holdout"][0]["searches"] <= off_res["holdout"][0]["searches"] + 0.25,
        "5_p95_ms_le_5": max_p95_ms <= 5.0,
        "5_max_one_commit_per_req": max_commits_req <= 1,
    }
    passed = all(checks.values())

    report = {
        "passed": passed,
        "candidate": candidate_policy_override,
        "pooled_n": pooled_n,
        "pooled_gain": round(mean_gain, 4),
        "pooled_ci_low": round(ci_low, 4),
        "pooled_ci_high": round(ci_high, 4),
        "pooled_wrong": pooled_wrong,
        "pooled_wrong_rate": round(pooled_wrong_rate, 4),
        "pooled_off_searches": round(pooled_off_searches, 4),
        "pooled_cand_searches": round(pooled_cand_searches, 4),
        "pooled_search_delta": round(pooled_cand_searches - pooled_off_searches, 4),
        "max_commits_per_req": max_commits_req,
        "max_p95_ms": round(max_p95_ms, 4),
        "per_set": {
            n: {
                "off_score": round(off_res[n][0]["score"], 4),
                "cand_score": round(cand_res[n][0]["score"], 4),
                "gain": round(gains[n][0], 4),
                "ci_low": round(gains[n][1], 4),
                "ci_high": round(gains[n][2], 4),
                "off_acc": round(off_res[n][0]["accuracy"], 4),
                "cand_acc": round(cand_res[n][0]["accuracy"], 4),
                "cand_wrong": int(cand_res[n][0]["wrong_commits"]),
                "cand_early": round(cand_res[n][0]["early_share"], 4),
                "off_searches": round(off_res[n][0]["searches"], 4),
                "cand_searches": round(cand_res[n][0]["searches"], 4),
                "cand_mean_ms": round(cand_res[n][0]["mean_ms_word"], 4),
                "cand_p95_ms": round(cand_res[n][0]["p95_ms_word"], 4),
            }
            for n in eval_sets
        },
        "checks": checks,
    }
    return passed, report


def write_final_eval_csv(out_path: Path) -> None:
    import csv
    import evaluate as ev

    splits = ee.load_all_splits()
    v1_parsing_off = {
        "ENABLE_HYPHEN_SIZE_SPLIT": False,
        "ENABLE_EXTENDED_NEGATION": False,
        "ENABLE_DAMERAU_FUZZY": False,
    }
    early_cand = {
        "ENABLE_EARLY_COMMIT": True,
        "QUIET_DELAY": 1,
        "MIN_SLOTS_FILLED": 2,
        "MAX_SEARCHES": 3,
        "MAX_COMMITS_PER_REQUEST": 1,
        "USE_PRIORS": True,
        "MIN_CONFIDENCE": 0.85,
        "BLOCK_MARKER_PREFIX": True,
        "USE_RISK_MODEL": False,
    }

    rows_out: List[dict] = []
    for ds_name in ("dev", "validate", "unseen", "holdout", "synth"):
        reqs = splits[ds_name]
        s_v1, r_v1 = ee.evaluate_requests(reqs, {"ENABLE_EARLY_COMMIT": False}, v1_parsing_off)
        s_fin, r_fin = ee.evaluate_requests(reqs, {"ENABLE_EARLY_COMMIT": False})
        s_early, r_early = ee.evaluate_requests(reqs, early_cand)

        def add_row(tag_label: str, idx_mask: List[int]) -> None:
            sub_v1 = [r_v1[i] for i in idx_mask]
            sub_fin = [r_fin[i] for i in idx_mask]
            sub_ear = [r_early[i] for i in idx_mask]
            sum_v1 = ev.summarise(sub_v1)
            sum_fin = ev.summarise(sub_fin)
            sum_ear = ev.summarise(sub_ear)
            g_v1, ci_l1, ci_h1 = paired_bootstrap_ci([x["score"] for x in sub_v1], [x["score"] for x in sub_fin], 42, 1000)
            g_ear, ci_le, ci_he = paired_bootstrap_ci([x["score"] for x in sub_fin], [x["score"] for x in sub_ear], 42, 1000)
            rows_out.append({
                "dataset": ds_name,
                "tag": tag_label,
                "n": len(sub_fin),
                "v1_off_score": round(sum_v1["score"], 4),
                "final_score": round(sum_fin["score"], 4),
                "gain_vs_v1_off": round(g_v1, 4),
                "v1_ci_low": round(ci_l1, 4),
                "v1_ci_high": round(ci_h1, 4),
                "final_acc": round(sum_fin["accuracy"], 4),
                "final_wrong": int(sum_fin["wrong_commits"]),
                "final_early": round(sum_fin["early_share"], 4),
                "final_searches": round(sum_fin["searches"], 4),
                "final_mean_ms": round(s_fin["mean_ms_word"], 4) if tag_label == "ALL" else "",
                "final_p95_ms": round(s_fin["p95_ms_word"], 4) if tag_label == "ALL" else "",
                "early_cand_score": round(sum_ear["score"], 4),
                "early_gain_vs_final": round(g_ear, 4),
                "early_ci_low": round(ci_le, 4),
                "early_ci_high": round(ci_he, 4),
                "early_wrong": int(sum_ear["wrong_commits"]),
                "early_searches": round(sum_ear["searches"], 4),
            })

        add_row("ALL", list(range(len(r_fin))))
        all_tags = sorted({t for r in r_fin for t in r.get("tags", [])}) + ["plain"]
        for t in all_tags:
            mask = [i for i, r in enumerate(r_fin) if (t in r.get("tags", [])) or (t == "plain" and not r.get("tags"))]
            if mask:
                add_row(t, mask)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows_out[0].keys()))
        writer.writeheader()
        writer.writerows(rows_out)
    print(f"Wrote {len(rows_out)} rows to {out_path}")


if __name__ == "__main__":
    if "--write-final-eval" in sys.argv:
        write_final_eval_csv(ROOT / "results" / "early" / "final_eval.csv")
        raise SystemExit(0)
    candidate = {
        "ENABLE_EARLY_COMMIT": True,
        "QUIET_DELAY": 1,
        "MIN_SLOTS_FILLED": 2,
        "MAX_SEARCHES": 3,
        "USE_PRIORS": True,
        "MIN_CONFIDENCE": 0.85,
        "BLOCK_MARKER_PREFIX": True,
        "USE_RISK_MODEL": False,
    }
    ok, rep = check_phase5_acceptance(candidate)
    print(json.dumps(rep, indent=2))
    raise SystemExit(0 if ok else 1)
