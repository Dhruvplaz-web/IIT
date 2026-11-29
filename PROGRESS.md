# Progress Log

- **Phase 0 (Baseline Lock):** Passed. `tests/run_cases.py` 10/10, `tools/check_filters.py` 300/300 (1.0000), `evaluate.py` SCORE 40.0, accuracy 1.000, wrong commits 0, searches/request 1.00, latency 0.08 ms/word. Tagged `v0.1-safe`.
- **Phase 1 (Synthetic & Stress):** Passed. Generated 1,800 items in `data/synth.jsonl` (`seed=42`). Stress score 39.8, accuracy 0.994 (`plain` 1.000, `correction` 1.000, `late_constraint` 1.000, `code_mixed` 0.995, `typo` 0.928), wrong commits 0.
- **Phase 2 (Commit Gate):** Implemented `build_priors.py` -> `priors.json`, updated `parsing.py` (`cue_pending`, `trailing_hedge`), `commit_policy.py`, `agent.py`. Dev SCORE 40.6 (wrong=0, searches=1.02). Synth SCORE 40.4 (wrong=21 on 3-4 word delayed corrections, searches=1.12).
- **Phase 3 (Automatic Tuning):** Completed `tools/sweep.py` (72 configs saved to `results/sweep.csv`). 0/72 configs had 0 wrong commits on both splits (`tune_wrong` min 4 at `QUIET_DELAY=5`, `val_wrong=0` across all 72). Mechanically fell back to `ENABLE_EARLY_COMMIT=False` (`v0.2-safe`). Re-ran suite: dev SCORE 40.0 (wrong=0), synth SCORE 39.8 (wrong=0).
- **Phase 4 (Learned Risk Model):** Skipped per rule ("Only if Phase 3 found a safe config").
