# Engineering Decisions Log

## 2026-11-29 — Phase 0: Baseline Lock (`v0.1-safe`)
- **Decision:** Lock `v0.1-safe` as the verified non-early-committing baseline.
- **Why:** `tests/run_cases.py` passed 10/10, `tools/check_filters.py` achieved 300/300 (1.0000 exact-5-slot accuracy), and `evaluate.py` reached accuracy 1.000, wrong commits 0, searches/request 1.00, latency 0.08 ms/word, and SCORE 40.0 (vs baseline 20.0, accuracy 0.527).
- **Numbers:** Accuracy 1.000, Score 40.0, Wrong Commits 0, Searches/Request 1.00.

## 2026-11-29 — Phase 1: Synthetic Generator & Stress Test
- **Decision:** Keep `synth.py` generating 1,800 catalogue-only stress requests (`seed=42`) into `data/synth.jsonl`, and log `typo` (0.928) as the only tag slightly below 0.95 due to conservative `fuzzy_min_ratio=0.84` on 5-6 char typo tokens.
- **Why:** Overall synthetic accuracy is 0.994 (exceeding the 0.93 pass rule), with `plain=1.000`, `correction=1.000`, `late_constraint=1.000`, `code_mixed=0.995`, and lowering `fuzzy_min_ratio` below 0.84 risks false-positive matches on unseen non-catalogue words.
- **Numbers:** 1,800 requests; Accuracy 0.994; Score 39.8; Wrong Commits 0; Searches/Request 1.00.

## 2026-11-29 — Phase 2: Commit Gate & Offline Priors
- **Decision:** Implemented offline `build_priors.py` -> `priors.json` (2,542 subset counts, no IDs/prices) and 7-gate `commit_policy.decide` with default `QUIET_DELAY=3, MIN_SLOTS_FILLED=3, MAX_SEARCHES=3, USE_PRIORS=True`.
- **Why:** On `dev.jsonl`, the gate earned +0.6 score (40.6 vs 40.0) with 0 wrong commits and 1.02 searches/req. However, on `data/synth.jsonl`, delayed corrections after 3-word fillers caused 21 wrong commits (score 40.4), showing `QUIET_DELAY=3` is still vulnerable to 3-4 word filler delays before a correction marker; Phase 3 will sweep `QUIET_DELAY` and other parameters mechanically.
- **Numbers:** Dev SCORE 40.6 (acc 1.000, wrong 0, searches 1.02); Synth SCORE 40.4 (acc 0.994, wrong 21, searches 1.12).
