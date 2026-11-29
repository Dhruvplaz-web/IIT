# Changelog

## `v1.0-safe` (2026-11-29)
- Added 220-request unseen-wording benchmark (`tools/build_unseen.py`, `data/unseen.jsonl`, `tools/eval_unseen.py` with `--log results/unseen_log.jsonl`).
- Generalized parser & lexicon (`build_lexicon.py`, `parsing.py`): `/-` price suffix stripping, hyphenated compound numbers (`twenty-five`), dual pre/post price cues, multiword waist numbers (`waist thirty four`), non-size follower distractor guards (`3 pairs`, `8 year old`), negation markers (`negation_ttl`), raising unseen accuracy from `0.900` (`35.5`) to `1.000` (`40.0`).
- Added crash-proofing & category-only fallback (`agent.py`), plus `tests/test_robustness.py` (6/6 pass).
- Added full `make train` / `make all` pipeline with pure-Python 5-fold CV logistic regression risk model (`train_risk.py` -> `risk_model.json`, `AUC=0.9188, Brier=0.0951`; `USE_RISK_MODEL=False` per acceptance criteria) and `TRAINING.md`.
- Enforced tunable `MAX_WASTED_SEARCHES_PER_REQUEST` (`tools/budget_sweep.py`) and added `tools/loss_report.py`, `QA_PREP.md`, `SUBMISSION_CHECKLIST.md`, `improvements_roadmap.py`, `tasks.py`, `tools/build_holdout.py` (`data/holdout.jsonl`: untuned `0.940` accuracy, `37.2` score, `0` wrong commits), and root `README.md`.

## `v0.2-safe` (2026-11-29)
- Added 1,800-request synthetic stress suite (`synth.py`, `data/synth.jsonl`, `tools/stress.py`).
- Implemented offline subset priors (`build_priors.py` -> `priors.json`) and 7-gate `commit_policy.decide`.
- Added automated 72-config grid search (`tools/sweep.py`, `results/sweep.csv`) selecting `ENABLE_EARLY_COMMIT=False` under zero-wrong-commit safety.
- Built interactive stdlib web demo (`demo/server.py`, `demo/index.html`) and initial submission docs.

## `v0.1-safe` (2026-11-29)
- Built offline lexicon generator (`build_lexicon.py` -> `lexicon.py`), streaming `Tracker` (`parsing.py`), base `Agent` (`agent.py`) with `frozenset` search caching and least-confident-first relaxation, `tools/profile_data.py`, `tools/check_filters.py` (`300/300` exact filters), and `tests/cases.jsonl` (`10/10`), scoring `40.0` (`1.000` accuracy, `0` wrong commits) vs baseline `20.0` (`0.527`).
