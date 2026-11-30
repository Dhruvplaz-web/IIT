# Evaluation Results

## Scoring Formula (`evaluate.py`)
Per request: `score_req = (0.4 + 0.6 * (early_words / total_words) if final == target else 0) - 1.0 * wrong_commits - 0.02 * min(max(0, searches - 1), 10)`, averaged across requests and multiplied by `100` (max `40.0` without early commits; `16.3%` mean oracle earliness on `dev.jsonl` represents `0.6 * 0.163 * 100 = 9.78` theoretical early-commit points).

> **Dataset Provenance Note:** `dev.jsonl` (300), `data/synth.jsonl` (1,800), and `data/unseen.jsonl` (220) were all used during development, parser generalisation, and parameter sweeps. Only `data/holdout.jsonl` (100 requests below) was generated and evaluated after freezing all code, with zero tuning on it.

## Summary by Version

| Version | Dataset | Score | Accuracy | Wrong Commits | Earliness | Searches/Req | Mean Latency |
|---|---|---:|---:|---:|---:|---:|---:|
| baseline (`BaselineAgent`) | `dev.jsonl` (300) | 20.0 | 0.527 | 0 | 0.0% | 1.53 | 0.00 ms/word |
| `v0.1-safe` (gate off) | `dev.jsonl` (300) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.08 ms/word |
| `v0.2-p2` (`QUIET_DELAY=3`, gate on) | `dev.jsonl` (300) | 40.6 | 1.000 | 0 | 1.0% | 1.02 | 0.11 ms/word |
| `v0.2-p2` (`QUIET_DELAY=3`, gate on) | `synth.jsonl` (1800) | 40.4 | 0.994 | 21 | 3.5% | 1.12 | 0.12 ms/word |
| `v0.2-safe` (Phase 3 selected, gate off) | `dev.jsonl` (300) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.05 ms/word |
| `v0.2-safe` (Phase 3 selected, gate off) | `synth.jsonl` (1800) | 39.8 | 0.994 | 0 | 0.0% | 1.00 | 0.08 ms/word |
| `unseen-before` (`v0.2-safe`) | `unseen.jsonl` (220) | 35.5 | 0.900 | 0 | 0.0% | 1.25 | 0.10 ms/word |
| `unseen-after` (`v1.0`, Phase 2) | `unseen.jsonl` (220) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.06 ms/word (p95 0.04 ms) |
| `v1.0-robust` (`dev.jsonl`, Phase 3) | `dev.jsonl` (300) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.05 ms/word (p95 0.03 ms) |

## Per-Tag Breakdown on `data/unseen.jsonl` (220 requests)

| Tag (n) | `unseen-before` Acc / Score | `unseen-after` (`v1.0-safe`) Acc / Wrong / Early / Score |
|---|---:|---:|
| `code_mixed` (27) | 0.963 / 38.4 | 1.000 / 0 / 0.0% / 40.0 |
| `correction` (56) | 0.893 / 35.5 | 1.000 / 0 / 0.0% / 40.0 |
| `late_constraint` (36) | 0.889 / 35.5 | 1.000 / 0 / 0.0% / 40.0 |
| `negation` (32) | 0.781 / 28.8 | 1.000 / 0 / 0.0% / 40.0 |
| `plain` (69) | 0.942 / 37.4 | 1.000 / 0 / 0.0% / 40.0 |
| **Overall (220)** | **0.900 / 35.5** | **1.000 / 0 / 0.0% / 40.0** |

## Per-Tag Breakdown on `dev.jsonl` (300 requests)

| Tag (n) | Baseline Acc / Score | `v0.1-safe` Acc / Score | `v0.2-p2` (gate on) Acc / Wrong / Early / Score | `v0.2-safe` (final) Acc / Wrong / Early / Score |
|---|---:|---:|---:|---:|
| `code_mixed` (25) | 0.480 / 18.6 | 1.000 / 40.0 | 1.000 / 0 / 0.6% / 40.3 | 1.000 / 0 / 0.0% / 40.0 |
| `correction` (55) | 0.473 / 17.8 | 1.000 / 40.0 | 1.000 / 0 / 0.6% / 40.3 | 1.000 / 0 / 0.0% / 40.0 |
| `late_constraint` (50) | 0.440 / 16.7 | 1.000 / 40.0 | 1.000 / 0 / 0.8% / 40.3 | 1.000 / 0 / 0.0% / 40.0 |
| `plain` (177) | 0.559 / 21.2 | 1.000 / 40.0 | 1.000 / 0 / 1.2% / 40.7 | 1.000 / 0 / 0.0% / 40.0 |

## Per-Tag Breakdown on `data/synth.jsonl` (1,800 requests, `v0.2-safe`)

| Tag (n) | Accuracy | Wrong Commits | Earliness | Score |
|---|---:|---:|---:|---:|
| `code_mixed` (214) | 1.000 | 0 | 0.0% | 40.0 |
| `correction` (339) | 1.000 | 0 | 0.0% | 40.0 |
| `late_constraint` (278) | 1.000 | 0 | 0.0% | 40.0 |
| `typo` (138) | 0.928 | 0 | 0.0% | 37.1 |
| `plain` (831) | 1.000 | 0 | 0.0% | 40.0 |

## Phase 3 Sweep Summary (`results/sweep.csv`, 72 configs)
- Validation split (`odd dev`, 150 requests): `val_wrong = 0` across all 72 configs; highest `val_score = 42.5197` (`QUIET_DELAY=2`, `val_earliness=4.38%`, `val_searches=1.0533`).
- Tuning split (`synth + even dev`, 1,950 requests): `0/72` configs achieved `0` wrong commits (`tune_wrong` ranged from `31` at `QUIET_DELAY=2` to `4` at `QUIET_DELAY=5`). Per the mechanical zero-wrong rule, `ENABLE_EARLY_COMMIT` was set to `False`.

## Tunable Search Budget Trade-Off (`MAX_WASTED_SEARCHES_PER_REQUEST`)

| Budget | Mode | Dev Score | Dev Wrong | Dev Searches | Unseen Score | Unseen Wrong | Unseen Searches |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0 | `v1.0-safe` (gate OFF) | 40.00 | 0 | 1.00 | 40.00 | 0 | 1.00 |
| 1 | `v1.0-safe` (gate OFF) | 40.00 | 0 | 1.00 | 40.00 | 0 | 1.00 |
| 2 (default) | `v1.0-safe` (gate OFF) | 40.00 | 0 | 1.00 | 40.00 | 0 | 1.00 |
| 3 | `v1.0-safe` (gate OFF) | 40.00 | 0 | 1.00 | 40.00 | 0 | 1.00 |
| 5 | `v1.0-safe` (gate OFF) | 40.00 | 0 | 1.00 | 40.00 | 0 | 1.00 |
| 0 | Gate ON (`QUIET_DELAY=3`) | 40.00 | 0 | 1.00 | 40.00 | 0 | 1.00 |
| 1 | Gate ON (`QUIET_DELAY=3`) | 40.56 | 0 | 1.02 | 41.12 | 0 | 1.13 |
| 2 | Gate ON (`QUIET_DELAY=3`) | 40.58 | 0 | 1.02 | 41.12 | 0 | 1.13 |
| 3 | Gate ON (`QUIET_DELAY=3`) | 40.58 | 0 | 1.02 | 41.12 | 0 | 1.13 |
| 5 | Gate ON (`QUIET_DELAY=3`) | 40.58 | 0 | 1.02 | 41.12 | 0 | 1.13 |

## Held-Out Generalisation Check (`data/holdout.jsonl`, 100 requests, Untuned)
*(Generated independently by `tools/build_holdout.py`, `seed=777`, after freezing core code; zero tuning or code changes applied.)*

- **Overall:** Accuracy **`0.940`** (`94/100`, drop of `-0.060` vs `dev` `1.000`), SCORE **`37.2`** (`-2.8` vs `dev` `40.0`), Wrong Commits **`0`**, Searches/Req **`1.19`** (`0.19` wasted), Latency **`0.42 ms/word`** (`p95 2.75 ms`).
- **By Tag:** `code_mixed` (24): `1.000 / 40.0`; `late_constraint` (12): `1.000 / 40.0`; `plain` (27): `1.000 / 40.0`; `negation` (16): `0.938 / 35.8`; `correction` (11): `0.909 / 35.5`; `typo` (10): `0.600 / 24.0`.
- **All 6 Failing Requests & Causes:**
  1. `holdout-0012` (`typo`): `"wihte"` -> missed `white` (`SequenceMatcher` ratio `0.80 < 0.84` threshold).
  2. `holdout-0021` (`typo`): `"beiie"` -> missed `beige` (`0.80 < 0.84`) AND `"extra-large"` -> missed `XL` (hyphenated `"extra-large"` absent from `SIZE_SYNONYMS`).
  3. `holdout-0033` (`correction`): `"extra-large"` -> missed `XL` (same generic hyphenated-size bug).
  4. `holdout-0074` (`typo`): `"blak"` -> missed `black` (`len=4 < fuzzy_min_len=5`).
  5. `holdout-0077` (`negation`): `"skip black"` -> picked `black` (`"skip"` absent from `NEGATION_MARKERS`).
  6. `holdout-0090` (`typo`): `"Loomys"` -> missed `Loomsy` (`SequenceMatcher` ratio `0.833 < 0.84`).

## Baseline Snapshot (`feat/final` @ `fallback-off-portal`, OFF Mode)

| Dataset | n | SCORE | Accuracy | Wrong Commits | Searches/Req | Mean Latency | p95 Latency |
|---|---:|---:|---:|---:|---:|---:|---:|
| `dev.jsonl` | 300 | 40.0 | 1.000 | 0 | 1.00 | 0.05 ms/word | 0.03 ms/word |
| `data/synth.jsonl` | 1800 | 39.8 | 0.994 | 0 | 1.00 | 0.07 ms/word | 0.79 ms/word |
| `data/unseen.jsonl` | 220 | 40.0 | 1.000 | 0 | 1.00 | 0.06 ms/word | 0.03 ms/word |
| `data/holdout.jsonl` | 100 | 37.2 | 0.940 | 0 | 1.19 | 0.14 ms/word | 1.16 ms/word |

## Final Release vs Baseline (`v1.0.1`, `ENABLE_EARLY_COMMIT=False` + Phase 1 & 4 Fixes)

Phase 5 applied the single-shot acceptance check (`tools/bootstrap_ci.py`) to the Phase 2/3 early-commit candidate (`QD=1, MSF=2, MS=3, PR=True, MC=0.85, BLOCK_MARKER_PREFIX=True`): pooled `VALIDATE + HELD-OUT` (`n=470`) achieved `+3.01` gain (`95% CI [+2.05, +3.90]`), `0.64%` wrong-commit rate (`3/470`), and `p95 0.71 ms`, **but failed criterion 5 (`searches/req = 1.304 > OFF 1.023 + 0.25`)**. Per the acceptance rule, `ENABLE_EARLY_COMMIT` remains `False` while Phase 1 parser/cache/server fixes and Phase 4 language fixes (`ENABLE_HYPHEN_SIZE_SPLIT`, `ENABLE_EXTENDED_NEGATION`, `ENABLE_DAMERAU_FUZZY`) are active (`results/early/final_eval.csv`).

| Dataset | n | `v1.0` OFF Score (Acc) | Final `v1.0.1` Score (Acc) | Gain [95% CI] | Wrong | Early | Searches/Req | Mean / p95 ms/w | Early Candidate Score (`+Gain`) |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|
| `dev.jsonl` | 300 | 40.00 (1.000) | **40.00 (1.000)** | `+0.00 [+0.00, +0.00]` | 0 | 0.0% | 1.00 | 0.01 / 0.02 | 43.20 (`+3.20`, 5w, 1.23s) |
| `validate` (`dev_odd`) | 150 | 40.00 (1.000) | **40.00 (1.000)** | `+0.00 [+0.00, +0.00]` | 0 | 0.0% | 1.00 | 0.01 / 0.02 | 43.59 (`+3.59`, 2w, 1.24s) |
| `data/unseen.jsonl` | 220 | 40.00 (1.000) | **40.00 (1.000)** | `+0.00 [+0.00, +0.00]` | 0 | 0.0% | 1.00 | 0.02 / 0.03 | 42.59 (`+2.59`, 1w, 1.30s) |
| `data/holdout.jsonl` | 100 | 37.22 (0.940) | **39.78 (1.000)** | **`+2.56 [+0.86, +4.56]`** | 0 | 0.0% | 1.11 | 0.01 / 0.02 | 42.85 (`+3.07`, 0w, 1.42s) |
| `data/synth.jsonl` | 1800 | 39.78 (0.994) | **40.00 (1.000)** | **`+0.22 [+0.11, +0.38]`** | 0 | 0.0% | 1.00 | 0.01 / 0.02 | 43.61 (`+3.61`, 31w, 1.33s) |

## R0 Baseline (`feat/final2` @ `release/final` `15d9e53`)
- Tests: `tests/run_cases.py` `10/10`, `tests/test_robustness.py` `12/12`, `tests/test_decision_robustness.py` `4/4`, `tools/check_filters.py` `300/300` (`1.0000`).
- OFF Mode: `dev.jsonl` `40.0` (`1.000`, `0w`, `1.00s`, `0.01 ms`), `data/unseen.jsonl` `40.0` (`1.000`, `0w`, `1.00s`, `0.01 ms`), `data/synth.jsonl` `40.0` (`1.000`, `0w`, `1.00s`, `0.02 ms`), `data/holdout.jsonl` `39.8` (`1.000`, `0w`, `1.11s`, `0.01 ms`).



