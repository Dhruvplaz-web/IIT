# Engineering Decisions Log

## 2026-11-29 — Phase 0: Baseline Lock (`v0.1-safe`)
- **Decision:** Lock `v0.1-safe` as the verified non-early-committing baseline.
- **Why:** `tests/run_cases.py` passed 10/10, `tools/check_filters.py` achieved 300/300 (1.0000 exact-5-slot accuracy), and `evaluate.py` reached accuracy 1.000, wrong commits 0, searches/request 1.00, latency 0.08 ms/word, and SCORE 40.0 (vs baseline 20.0, accuracy 0.527).
- **Numbers:** Accuracy 1.000, Score 40.0, Wrong Commits 0, Searches/Request 1.00.
