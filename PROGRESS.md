# Progress Log

- **Phase 0 (Baseline Lock):** Passed. `tests/run_cases.py` 10/10, `tools/check_filters.py` 300/300 (1.0000), `evaluate.py` SCORE 40.0, accuracy 1.000, wrong commits 0, searches/request 1.00, latency 0.08 ms/word. Tagged `v0.1-safe`.
- **Phase 1 (Synthetic & Stress):** Passed. Generated 1,800 items in `data/synth.jsonl` (`seed=42`). Stress score 39.8, accuracy 0.994 (`plain` 1.000, `correction` 1.000, `late_constraint` 1.000, `code_mixed` 0.995, `typo` 0.928), wrong commits 0.
