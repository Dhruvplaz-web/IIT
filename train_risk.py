"""Offline pure-Python logistic regression risk model trainer.

Predicts whether a shopping request will still be revised/updated after a
given prefix. Uses 5-fold CV grouped by request ID over data/synth.jsonl +
dev.jsonl (data/unseen.jsonl is strictly held out), reports AUC, Brier score,
and a 10-bin calibration table, fits final weights on synth + ALL dev, and
writes risk_model.json.

Python 3.9 compatible, standard library only.
"""
import json
import math
from pathlib import Path
import random
import sys
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from commit_policy import RISK_FEATURE_NAMES, extract_risk_features  # noqa: E402
from parsing import Tracker  # noqa: E402

CONFIG = {
    "seed": 42,
    "n_folds": 5,
    "epochs": 25,
    "lr_grid": [0.15, 0.30],
    "l2_grid": [0.001, 0.01, 0.1],
    "synth_path": ROOT / "data" / "synth.jsonl",
    "dev_path": ROOT / "dev.jsonl",
    "output_path": ROOT / "risk_model.json",
    "slot_keys": ("category", "colour", "size", "brand", "max_price"),
}


def _sigmoid(z: float) -> float:
    if z >= 0.0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


def _load_requests() -> List[dict]:
    reqs: List[dict] = []
    with CONFIG["synth_path"].open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                reqs.append(json.loads(line))
    with CONFIG["dev_path"].open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                row = json.loads(line)
                if int(row["id"].split("-")[1]) % 2 == 0:
                    reqs.append(row)
    return reqs


def _build_prefix_dataset(reqs: List[dict]) -> Tuple[List[List[float]], List[int], List[str]]:
    xs: List[List[float]] = []
    ys: List[int] = []
    rids: List[str] = []
    slot_keys = CONFIG["slot_keys"]

    for req in reqs:
        words = req["words"]
        if len(words) < 3:
            continue
        t = Tracker()
        snapshots = []
        for pos, w in enumerate(words, 1):
            st = t.update(w)
            cur_vals = {k: st["slots"][k][0] for k in slot_keys}
            if pos < len(words):
                filled = sum(1 for v in cur_vals.values() if v is not None)
                if filled >= 2:
                    snapshots.append((pos, cur_vals, extract_risk_features(st, pos)))
        final_state = t.finalize()
        final_vals = {k: final_state["slots"][k][0] for k in slot_keys}

        for _pos, cur_vals, feats in snapshots:
            revised_later = 1 if any(cur_vals[k] != final_vals[k] for k in slot_keys) else 0
            xs.append(feats)
            ys.append(revised_later)
            rids.append(req["id"])
    return xs, ys, rids


def _fit_logreg(
    xs: List[List[float]],
    ys: List[int],
    indices: List[int],
    lr: float,
    l2: float,
    epochs: int,
    seed: int,
) -> Tuple[List[float], float]:
    n_feat = len(xs[0])
    w = [0.0] * n_feat
    b = 0.0
    rng = random.Random(seed)
    order = list(indices)

    for ep in range(epochs):
        rng.shuffle(order)
        step_lr = lr / (1.0 + 0.08 * ep)
        for idx in order:
            x = xs[idx]
            y = ys[idx]
            z = b + sum(wj * xj for wj, xj in zip(w, x))
            p = _sigmoid(z)
            err = p - y
            b -= step_lr * err
            for j in range(n_feat):
                w[j] -= step_lr * (err * x[j] + l2 * w[j])
    return w, b


def _predict_probs(xs: List[List[float]], indices: List[int], w: List[float], b: float) -> List[float]:
    return [_sigmoid(b + sum(wj * xj for wj, xj in zip(w, xs[i]))) for i in indices]


def _roc_auc(probs: List[float], ys: List[int]) -> float:
    paired = sorted(zip(probs, ys), key=lambda t: t[0])
    n_pos = sum(ys)
    n_neg = len(ys) - n_pos
    if n_pos == 0 or n_neg == 0:
        return 0.5
    rank_sum = 0.0
    i = 0
    while i < len(paired):
        j = i + 1
        while j < len(paired) and paired[j][0] == paired[i][0]:
            j += 1
        avg_rank = 0.5 * ((i + 1) + j)
        pos_in_tie = sum(y for _p, y in paired[i:j])
        rank_sum += pos_in_tie * avg_rank
        i = j
    return (rank_sum - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg)


def _brier(probs: List[float], ys: List[int]) -> float:
    return sum((p - y) ** 2 for p, y in zip(probs, ys)) / len(ys)


def _calibration_table(probs: List[float], ys: List[int], n_bins: int = 10) -> List[Dict[str, object]]:
    bins = [{"count": 0, "sum_p": 0.0, "sum_y": 0} for _ in range(n_bins)]
    for p, y in zip(probs, ys):
        b = min(n_bins - 1, int(p * n_bins))
        bins[b]["count"] += 1
        bins[b]["sum_p"] += p
        bins[b]["sum_y"] += y
    table: List[Dict[str, object]] = []
    for i, info in enumerate(bins):
        cnt = info["count"]
        table.append({
            "bin": f"{i / n_bins:.1f}-{(i + 1) / n_bins:.1f}",
            "count": cnt,
            "mean_pred": round(info["sum_p"] / cnt, 4) if cnt else None,
            "emp_rate": round(info["sum_y"] / cnt, 4) if cnt else None,
        })
    return table


def main() -> int:
    reqs = _load_requests()
    xs, ys, rids = _build_prefix_dataset(reqs)

    unique_ids = sorted(set(rids))
    rng = random.Random(CONFIG["seed"])
    rng.shuffle(unique_ids)
    n_folds = int(CONFIG["n_folds"])
    fold_of_id = {rid: idx % n_folds for idx, rid in enumerate(unique_ids)}

    best_score = -1.0
    best_cfg = (CONFIG["lr_grid"][0], CONFIG["l2_grid"][0])
    best_oof_probs: List[float] = []
    best_oof_ys: List[int] = []
    best_auc = 0.0
    best_brier = 1.0

    for lr in CONFIG["lr_grid"]:
        for l2 in CONFIG["l2_grid"]:
            oof_probs: List[float] = []
            oof_ys: List[int] = []
            for fold in range(n_folds):
                train_idx = [i for i, rid in enumerate(rids) if fold_of_id[rid] != fold]
                val_idx = [i for i, rid in enumerate(rids) if fold_of_id[rid] == fold]
                w, b = _fit_logreg(xs, ys, train_idx, lr, l2, int(CONFIG["epochs"]), int(CONFIG["seed"]) + fold)
                probs = _predict_probs(xs, val_idx, w, b)
                oof_probs.extend(probs)
                oof_ys.extend(ys[i] for i in val_idx)
            auc = _roc_auc(oof_probs, oof_ys)
            brier = _brier(oof_probs, oof_ys)
            # Maximize AUC with tie-break on lower Brier
            score = auc - 0.1 * brier
            if score > best_score:
                best_score = score
                best_cfg = (lr, l2)
                best_oof_probs = oof_probs
                best_oof_ys = oof_ys
                best_auc = auc
                best_brier = brier

    # Final fit on ALL synth + dev prefixes
    all_idx = list(range(len(xs)))
    final_w, final_b = _fit_logreg(xs, ys, all_idx, best_cfg[0], best_cfg[1], int(CONFIG["epochs"]), int(CONFIG["seed"]))
    cal = _calibration_table(best_oof_probs, best_oof_ys)

    model = {
        "seed": CONFIG["seed"],
        "n_requests": len(unique_ids),
        "n_prefixes": len(xs),
        "positive_rate": round(sum(ys) / len(ys), 4),
        "features": RISK_FEATURE_NAMES,
        "weights": [round(val, 6) for val in final_w],
        "bias": round(final_b, 6),
        "best_hparams": {"lr": best_cfg[0], "l2": best_cfg[1], "epochs": CONFIG["epochs"]},
        "cv_auc": round(best_auc, 4),
        "cv_brier": round(best_brier, 4),
        "calibration_10bin": cal,
    }
    CONFIG["output_path"].write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")

    print(f"Trained risk model on {len(unique_ids)} requests ({len(xs)} prefixes, pos_rate={model['positive_rate']})")
    print(f"5-fold CV best hparams: lr={best_cfg[0]}, l2={best_cfg[1]} -> AUC={best_auc:.4f}, Brier={best_brier:.4f}")
    print("Weights:")
    for name, wv in zip(RISK_FEATURE_NAMES, model["weights"]):
        print(f"  {name:24s} {wv:+.6f}")
    print(f"  {'bias':24s} {model['bias']:+.6f}")
    print("\n10-bin OOF calibration:")
    for row in cal:
        print(f"  {row['bin']}  n={row['count']:5d}  pred={row['mean_pred']}  emp={row['emp_rate']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
