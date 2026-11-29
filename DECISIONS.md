# Engineering Decisions Log

## 2026-11-29 — Phase 0: Baseline Lock (`v0.1-safe`)
- **Decision:** Lock `v0.1-safe` as the verified non-early-committing baseline.
- **Why:** `tests/run_cases.py` passed 10/10, `tools/check_filters.py` achieved 300/300 (1.0000 exact-5-slot accuracy), and `evaluate.py` reached accuracy 1.000, wrong commits 0, searches/request 1.00, latency 0.08 ms/word, and SCORE 40.0 (vs baseline 20.0, accuracy 0.527).
- **Numbers:** Accuracy 1.000, Score 40.0, Wrong Commits 0, Searches/Request 1.00.

## 2026-11-29 — Phase 1: Synthetic Generator & Stress Test
- **Decision:** Keep `synth.py` generating 1,800 catalogue-only stress requests (`seed=42`) into `data/synth.jsonl`, and log `typo` (0.928) as the only tag slightly below 0.95 due to conservative `fuzzy_min_ratio=0.84` on 5-6 char typo tokens.
- **Why:** Overall synthetic accuracy is 0.994 (exceeding the 0.93 pass rule), with `plain=1.000`, `correction=1.000`, `late_constraint=1.000`, `code_mixed=0.995`, and lowering `fuzzy_min_ratio` below 0.84 risks false-positive matches on unseen non-catalogue words.
- **Numbers:** 1,800 requests; Accuracy 0.994; Score 39.8; Wrong Commits 0; Searches/Request 1.00.
