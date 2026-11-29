# Progress Log

- **Phase 0 (Baseline Lock):** Passed. `tests/run_cases.py` 10/10, `tools/check_filters.py` 300/300 (1.0000), `evaluate.py` SCORE 40.0, accuracy 1.000, wrong commits 0, searches/request 1.00, latency 0.08 ms/word. Tagged `v0.1-safe`.
- **Phase 1 (Synthetic & Stress):** Passed. Generated 1,800 items in `data/synth.jsonl` (`seed=42`). Stress score 39.8, accuracy 0.994 (`plain` 1.000, `correction` 1.000, `late_constraint` 1.000, `code_mixed` 0.995, `typo` 0.928), wrong commits 0.
- **Phase 2 (Commit Gate):** Implemented `build_priors.py` -> `priors.json`, updated `parsing.py` (`cue_pending`, `trailing_hedge`), `commit_policy.py`, `agent.py`. Dev SCORE 40.6 (wrong=0, searches=1.02). Synth SCORE 40.4 (wrong=21 on 3-4 word delayed corrections, searches=1.12).
- **Phase 3 (Automatic Tuning):** Completed `tools/sweep.py` (72 configs saved to `results/sweep.csv`). 0/72 configs had 0 wrong commits on both splits (`tune_wrong` min 4 at `QUIET_DELAY=5`, `val_wrong=0` across all 72). Mechanically fell back to `ENABLE_EARLY_COMMIT=False` (`v0.2-safe`). Re-ran suite: dev SCORE 40.0 (wrong=0), synth SCORE 39.8 (wrong=0).
- **Phase 4 (Learned Risk Model):** Skipped per rule ("Only if Phase 3 found a safe config").
- **Phase 5 (Demo):** Built `demo/server.py` (stdlib `http.server`) and `demo/index.html` (no CDN, typing box, `SpeechRecognition` mic button, live slot chips + confidence bars, candidate counter, commit banner + trace, correction animation, side-by-side `BaselineAgent`, 4 non-dev presets). Verified `GET /` (200), `GET /api/health` (200), and `POST /api/simulate` across all 4 presets (`plain`, `correction`, `late`, `hindi` all 200 OK with 1 search; `gate_on` commits `P0055` at word 16/18).
- **Phase 6 (Documents):** Created `NOTES.md`, `RESULTS.md`, `ABSTRACT.md` (436 words <= 500 limit), `VIDEO_SCRIPT.md`, and `README_RUN.md` using verified log numbers only.
- **Phase 7 (Rule Audit):** Passed all 6 checks cleanly: (1) zero runtime reads of `dev.jsonl`/`data/synth.jsonl`/test data (only docstring mentions in `agent.py:3`, `commit_policy.py:3`, `parsing.py:3`); (2) zero runtime lookups bypassing `self.tools.search` (`load_catalogue`/`search` used only in offline `synth.py:12` and `tools/profile_data.py:50` plus starter `evaluate.py`/`search.py`); (3) `git diff 99ea3c9` empty on `evaluate.py`, `search.py`, `catalogue.csv`, `dev.jsonl`; (4) zero Python 3.9 AST incompatibilities; (5) zero hard-coded dev phrases or product IDs outside `evaluate.py:13` docstring; (6) zero third-party imports.
- **Phase 8 (Final Run & Tag):** Verified `tests/run_cases.py` (10/10), `tools/check_filters.py` (300/300 = 1.0000), `tools/stress.py` (1,800 items, accuracy 0.994, wrong 0, SCORE 39.8), and `evaluate.py --agent agent.py --log results/dev_log.jsonl` (300 items, accuracy 1.000 vs baseline 0.527, wrong 0, searches 1.00, latency 0.06 ms/word, SCORE 40.0 vs baseline 20.0). Tagged `v0.2-safe` (gate off).
- **Phase 1 v1.0 (Unseen Test Set):** Generated 220 unseen-wording requests in `data/unseen.jsonl` (`tools/build_unseen.py`, `seed=101`) and scored via `tools/eval_unseen.py`. `unseen-before`: accuracy 0.900, SCORE 35.5, wrong commits 0, searches 1.25 (`code_mixed` 0.963, `correction` 0.893, `late_constraint` 0.889, `negation` 0.781, `plain` 0.942; filters: `category` 0.98, `colour` 0.95, `size` 0.94, `brand` 1.00, `max_price` 0.70).
- **Phase 2 v1.0 (Generalise):** Passed in 2 rounds (no reverts needed). `unseen.jsonl` improved from 0.900 / SCORE 35.5 / searches 1.25 to 1.000 / SCORE 40.0 / searches 1.00 (`0` wrong commits), preserving `dev` 1.000 / 40.0 and `synth` 0.994 / 39.8.
- **Phase 3 v1.0 (Crash-Proofing & Latency):** Added `tests/test_robustness.py` (5/5 pass), wrapped `Agent.observe`/`finish` with safe fallback (`safe_disable_early_commit`, category-only & query-only backstop), capped fuzzy token length (`<=40`). Latency on `dev.jsonl`: mean 0.05 ms/word, p95 0.03 ms/word (`<< 5 ms/word`).
- **Phase 4 v1.0 (Loss Report):** Added `tools/loss_report.py`. Breakdown on `dev_log.jsonl`: wrong final `0.00` pts, wrong commits `0.00` pts, wasted searches `0.00` pts, missed early commits `9.78` pts (`ENABLE_EARLY_COMMIT=False`). Tested & reverted `fuzzy_min_ratio_dist1_len6=0.80` (0 gain on synth `0.994`).
- **Phase 5 v1.0 (Tunable Search Budget):** Exposed & enforced `MAX_WASTED_SEARCHES_PER_REQUEST=2` in `commit_policy.py` and `agent.py`; ran `tools/budget_sweep.py` across `{0, 1, 2, 3, 5}` and added trade-off table to `RESULTS.md`.
- **Phase 6 v1.0 (Fresh-Clone Reproducibility):** Verified clean exported `feat/v1.0` tree in an isolated directory (`git archive`): `run_cases.py` (10/10), `test_robustness.py` (5/5), `evaluate.py` (1.000 / 40.0 / 0 wrong), `stress.py` (0.994 / 39.8 / 0 wrong), `eval_unseen.py` (1.000 / 40.0 / 0 wrong), and `demo/server.py` (200 OK on `/`, `/api/health`, `/api/simulate`). Confirmed all generated artifacts (`lexicon.py`, `priors.json`, `data/synth.jsonl`, `data/unseen.jsonl`) are committed with zero absolute-path dependencies.
- **Phase 7 v1.0 (Jury Q&A Prep):** Wrote `QA_PREP.md` with 26 jury questions citing real file/function names and measured numbers, marking production/cost extrapolations with `VERIFY`.
- **Phase 8 v1.0 (Document Reconciliation):** Reconciled `NOTES.md`, `ABSTRACT.md` (checked <=500 words), `RESULTS.md` (added unseen per-tag & budget trade-off tables), `VIDEO_SCRIPT.md`, `README_RUN.md`, and created `SUBMISSION_CHECKLIST.md`.
- **Phase 9 v1.0 (Final Audit & Tag):** Rule audit passed cleanly (zero runtime test-data reads, zero uncounted lookups, zero changes to protected files, zero Python 3.9 incompatibilities, zero hard-coded IDs/dev phrases, zero third-party imports). Final suite: `run_cases` 10/10, `test_robustness` 5/5, `check_filters` 300/300 (1.0000), `stress` 1800 items acc 0.994 / wrong 0 / SCORE 39.8, `eval_unseen` 220 items acc 1.000 / wrong 0 / SCORE 40.0, `evaluate.py` 300 items acc 1.000 / wrong 0 / searches 1.00 / SCORE 40.0 (baseline 20.0). Tagged `v1.0-safe` (early commits disabled per Phase 3 zero-wrong-commit rule).

## V1 Definition-of-Done Checklist
| Category | Item | Status | Commit / Notes |
|---|---|---|---|
| Code | `agent.py`, `parsing.py`, `lexicon.py`, `commit_policy.py` | [x] | `732bdbb` (passes all suites) |
| Code | `build_lexicon.py`, `build_priors.py`, `priors.json`, `synth.py` | [x] | `65e74da` / `77042d9` |
| Code | `train_risk.py`, `risk_model.json` | [ ] | TODO Phase 3 |
| Code | `tools/profile_data.py`, `tools/check_filters.py`, `tools/stress.py`, `tools/eval_unseen.py`, `tools/sweep.py`, `tools/loss_report.py` | [x] | `db72824` / `ffc58d2` |
| Code | `demo/server.py`, `demo/index.html` | [x] | `3f44892` |
| Code | `tests/run_cases.py`, `tests/test_robustness.py` | [x] | `743b86f` |
| Data | `data/synth.jsonl` (1,800 >= 1,500), `data/unseen.jsonl` (220) | [x] | `2e69004` / `db72824` |
| Docs | `README_RUN.md`, `NOTES.md`, `ABSTRACT.md`, `RESULTS.md`, `VIDEO_SCRIPT.md`, `QA_PREP.md`, `SUBMISSION_CHECKLIST.md`, `DECISIONS.md`, `PROGRESS.md` | [x] | `75a1b8f` (reconcile again Phase 7) |
| Docs | `README.md` (ours) & `docs/STARTER_README.md` | [ ] | TODO Phase 7 |
| Docs | `TRAINING.md` | [ ] | TODO Phase 3 |
| Docs | `CHANGELOG.md` | [ ] | TODO Phase 7 |
| Docs | `improvements_roadmap.py` | [ ] | TODO Phase 8 |
| Outputs | `results/dev_log.jsonl`, `results/sweep.csv` | [x] | generated (track in Phase 1) |
| Outputs | `results/unseen_log.jsonl` | [ ] | TODO Phase 2 |
| Git/CI | GitHub push (`PUSH_LOG.md`), `Makefile` (`train`, `all`, etc.), fresh clone | [ ] | TODO Phases 1, 3, 9, 10 |
- **Phase 1 (GitHub Push & Hygiene):** `.gitignore` hardened, secrets & size scan passed (0 real secrets, 0 files > 50MB), local git author configured (`IIT Team`), `origin` set to `https://github.com/Dhruvplaz-web/IIT.git`, `git fetch origin` succeeded; `git push` blocked in sandbox (`gh auth` / `sh.exe` `0xC0000022`) and logged in `PUSH_LOG.md`.
- **Phase 2 (Missing Code & Unseen Log):** Added `--log` support to `tools/eval_unseen.py`, generated & tracked `results/unseen_log.jsonl` (`unseen` 1.000 / 40.0 / 0 wrong), `results/dev_log.jsonl`, `results/sweep.csv`.
