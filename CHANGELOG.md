# Changelog

## `v1.0.1` (2026-11-30)
- **Safe Parser, Agent & Server Fixes:** Reset open numbers on early numeric-size exit, cleared `size_cue_ttl` on letter-size matches, guarded `>12`-digit integer overflow, bounded per-word fuzzy lookup via length/charset pruning + LRU cache (`100k` filler words `< 5s`), keyed `Agent._cached_search` on `(query_tokens, filters)` in `O(1)`/word, moved risk veto before `"search"`, capped `MAX_COMMITS_PER_REQUEST=1`, and hardened `demo/server.py` (64 KB `413`, UTF-8/surrogate/recursion `400`, `2000`-char text limit, exclusive port conflict check).
- **Early-Commit Grid, Hardening & Acceptance Check:** Swept 72 configs (`tools/early_eval.py`, `results/early/grid.csv`) selecting `QD=1, MSF=2, MS=3` on `TUNE`; added default-OFF gate switches (`BLOCK_MARKER_PREFIX`, `BLOCK_OPEN_CLAUSE_TAIL`, `BLOCK_CONDITIONAL_TAIL`) and retrained `risk_model.json` strictly on `TUNE` (`AUC=0.9287, Brier=0.0903`). Single-shot Phase 5 check (`tools/bootstrap_ci.py`, `n=470`) measured `+3.01` gain (`95% CI [+2.05, +3.90]`, `0.64%` wrong) but failed `searches <= OFF + 0.25` (`1.304 > 1.273`), keeping `ENABLE_EARLY_COMMIT=False`. Added `tests/test_decision_robustness.py` (`4/4` pass).
- **General Language Classes (`Phase 4` + `R1a` Tightening):** Enabled hyphenated size splitting (`ENABLE_HYPHEN_SIZE_SPLIT`), extended negation markers `"skip"`/`"without"`/`"avoid"` via `build_lexicon.py` -> `lexicon.py` (`ENABLE_EXTENDED_NEGATION`), and guarded Damerau fuzzy matching (`ENABLE_DAMERAU_FUZZY`, tightened after `R1a` catalogue audit to `dl_fuzzy_min_len=5, dl_min_ratio=0.83, dl_margin=0.05` -> `0` FPs across all 4 request sets and all 304 `catalogue.csv` words), raising `synth` (`used during dev`) to `40.0` (`1.000`) and `holdout` (`used to guide parser fixes, not independent`) from `37.2` (`0.940`) to **`39.0` (`0.980`)** (`0.01–0.02 ms/word`). Also relabeled provenance across docs and `demo/` (`/api/metrics` `used_for_tuning=True`), and recorded `R2a` criterion 5a change in `DECISIONS.md`.

## `v1.0-safe` (2026-11-29)
- Added 220-request unseen-wording benchmark (`tools/build_unseen.py`, `data/unseen.jsonl`, `tools/eval_unseen.py` with `--log results/unseen_log.jsonl`).
- Generalized parser & lexicon (`build_lexicon.py`, `parsing.py`): `/-` price suffix stripping, hyphenated compound numbers (`twenty-five`), dual pre/post price cues, multiword waist numbers (`waist thirty four`), non-size follower distractor guards (`3 pairs`, `8 year old`), negation markers (`negation_ttl`), raising unseen accuracy from `0.900` (`35.5`) to `1.000` (`40.0`).
- Added crash-proofing & category-only fallback (`agent.py`), plus `tests/test_robustness.py` (6/6 pass).
- Added full `make train` / `make all` pipeline with pure-Python 5-fold CV logistic regression risk model (`train_risk.py` -> `risk_model.json`, `AUC=0.9188, Brier=0.0951`; `USE_RISK_MODEL=False` per acceptance criteria) and `TRAINING.md`.
- Enforced tunable `MAX_WASTED_SEARCHES_PER_REQUEST` (`tools/budget_sweep.py`) and added `tools/loss_report.py`, `QA_PREP.md`, `SUBMISSION_CHECKLIST.md`, `improvements_roadmap.py`, `tasks.py`, `tools/build_holdout.py` (`data/holdout.jsonl`: `0.940` accuracy, `37.2` score, `0` wrong commits at `v1.0-safe`; later used to guide Phase 4 fixes, not an independent estimate), and root `README.md`.

## `v0.2-safe` (2026-11-29)
- Added 1,800-request synthetic stress suite (`synth.py`, `data/synth.jsonl`, `tools/stress.py`).
- Implemented offline subset priors (`build_priors.py` -> `priors.json`) and 7-gate `commit_policy.decide`.
- Added automated 72-config grid search (`tools/sweep.py`, `results/sweep.csv`) selecting `ENABLE_EARLY_COMMIT=False` under zero-wrong-commit safety.
- Built interactive stdlib web demo (`demo/server.py`, `demo/index.html`) and initial submission docs.

## `v0.1-safe` (2026-11-29)
- Built offline lexicon generator (`build_lexicon.py` -> `lexicon.py`), streaming `Tracker` (`parsing.py`), base `Agent` (`agent.py`) with `frozenset` search caching and least-confident-first relaxation, `tools/profile_data.py`, `tools/check_filters.py` (`300/300` exact filters), and `tests/cases.jsonl` (`10/10`), scoring `40.0` (`1.000` accuracy, `0` wrong commits) vs baseline `20.0` (`0.527`).
