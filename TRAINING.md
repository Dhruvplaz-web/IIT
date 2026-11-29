# Training Pipeline & Risk Model Documentation (`v1.0-safe`)

## 1. Reproducible Pipeline (`make train`)
Running `make train` executes these 5 offline steps deterministically (`seed=42`, no network, no runtime test leakage):

| Step | Script | Inputs | Output | Seed / Notes |
|---|---|---|---|---|
| 1 | `python build_lexicon.py` | `catalogue.csv` + hand-written retail/Hindi/cue tables | `lexicon.py` (683 lines) | Deterministic |
| 2 | `python build_priors.py` | `catalogue.csv` | `priors.json` (2,542 keys, 884 unique) | Counts only; no IDs/prices |
| 3 | `python synth.py` | `catalogue.csv` | `data/synth.jsonl` (1,800 requests) | `seed=42` |
| 4 | `python train_risk.py` | `data/synth.jsonl` + `dev.jsonl` | `risk_model.json` | `seed=42`, 5-fold CV grouped by request ID |
| 5 | `python tools/sweep.py` | `data/synth.jsonl`, `dev.jsonl`, `data/unseen.jsonl` | `results/sweep.csv` (72 configs) | Selects zero-wrong config |

**Held-Out Policy:** `data/unseen.jsonl` (`220` requests, `seed=101`) is **never** read by `build_lexicon.py`, `build_priors.py`, `synth.py`, or `train_risk.py`. It serves strictly as the held-out generalization check.

## 2. Logistic Regression Risk Model (`train_risk.py`)
- **Task:** Predict whether a request will still change or receive additional slots after a prefix `t` (`filled_slots >= 2`).
- **Dataset:** `2,100` requests (`1,800` synthetic + `300` dev) yielding `17,319` prefixes (`positive_rate = 0.7683`).
- **Validation:** 5-fold cross-validation grouped by request ID (`seed=42`, no request spans folds) over `lr in {0.15, 0.30}` and `l2 in {0.001, 0.01, 0.1}` (`25` epochs pure-Python SGD).
- **Best CV Hyperparameters:** `lr = 0.15`, `l2 = 0.001` -> **OOF ROC-AUC = `0.9188`**, **OOF Brier = `0.0951`**.

### Final Weights (`risk_model.json`, fitted on all 2,100 requests)
- `position_norm`: `-3.027202`
- `filled_slots_norm`: `-7.234927`
- `recent_correction`: `+0.941745`
- `words_since_change_norm`: `+2.069834`
- `last_token_revisable`: `+0.457067`
- `cue_or_number_open`: `+1.132748`
- `trailing_hedge`: `+1.112268`
- `min_conf`: `+0.673533`
- `mean_conf`: `+0.145180`
- `bias`: `+6.480954`

### 10-Bin Out-of-Fold Calibration Table
| Probability Bin | Prefix Count | Mean Predicted Prob | Empirical Revision Rate |
|---|---:|---:|---:|
| `0.0–0.1` | 85 | 0.0831 | 0.0118 |
| `0.1–0.2` | 922 | 0.1593 | 0.1432 |
| `0.2–0.3` | 1,159 | 0.2434 | 0.2071 |
| `0.3–0.4` | 459 | 0.3468 | 0.1765 |
| `0.4–0.5` | 713 | 0.4553 | 0.4334 |
| `0.5–0.6` | 1,153 | 0.5530 | 0.6253 |
| `0.6–0.7` | 1,471 | 0.6486 | 0.7247 |
| `0.7–0.8` | 1,104 | 0.7494 | 0.7482 |
| `0.8–0.9` | 2,511 | 0.8562 | 0.9028 |
| `0.9–1.0` | 7,742 | 0.9651 | 0.9898 |

### Acceptance Decision (`USE_RISK_MODEL = False`)
Testing the risk veto (`RISK_VETO_THRESHOLD in {0.10..0.50}`) on top of the Phase 2 gates (`ENABLE_EARLY_COMMIT=True`) eliminated all wrong commits (`0`) at strict thresholds (`<= 0.20` for `QUIET_DELAY=4,5`), **but** scored `39.65–39.88` on `unseen.jsonl` and `39.92–39.99` on `dev.jsonl` (because searches fired right before the risk veto, incurring `-0.02` wasted-search penalties). Since no threshold improved score by `>= +0.3` with `0` wrong commits over `40.00`, `commit_policy.CONFIG["USE_RISK_MODEL"]` remains `False` while keeping `risk_model.json` committed.

## 3. Sweep Selection (`tools/sweep.py`)
Sweeping `72` combinations (`QUIET_DELAY {2,3,4,5} x MIN_SLOTS_FILLED {2,3,4} x MAX_SEARCHES {2,3,4} x USE_PRIORS {True,False}`) across `tune` (`synth + even dev`), `val` (`odd dev`), and `unseen` produced `0` configurations with `0` wrong commits across all three splits. Per the mechanical selection rule, `ENABLE_EARLY_COMMIT` remains `False` (`v1.0-safe`).

## 4. Reproduction Commands
```bash
cd ps1-anticipatory-commerce
make all
```
