# Documentation Consistency Audit (`DOC_ISSUES_B.md`)

Audited on `2026-11-29` on branch `feat/b-lite` (no benchmark numbers edited).

## 1. Existing `data/*.jsonl` Files on Disk
- `data/holdout.jsonl`: **exists** (`100` lines)
- `data/synth.jsonl`: **exists** (`1,800` lines)
- `data/unseen.jsonl`: **exists** (`220` lines)
- Root `dev.jsonl`: **exists** (`300` lines)

All `data/*.jsonl` datasets cited in `README.md`, `RESULTS.md`, `TRAINING.md`, `DECISIONS.md`, `NOTES.md`, `QA_PREP.md`, `CHANGELOG.md`, `PROGRESS.md`, and `VIDEO_SCRIPT.md` have matching files under `data/`.

## 2. Doc Claims / File References Without Matching Files on Disk
- **`SUBMISSION_CHECKLIST.md` (lines 9, 25, 26):** references `agentx_challenge1_demo.mp4` — **no matching file** in the repository (manual screen recording not yet created/uploaded).
- **`submission_package/LINKS.txt` (lines 3, 4):** contains placeholder tokens `<PASTE_DRIVE_OR_VIDEO_LINK_HERE>` and `<PASTE_DRIVE_FOLDER_LINK_HERE>` instead of live URLs.
- **`.gitignore` (lines 16–18):** references `results/v0.1_log.jsonl`, `results/v0.2_*.jsonl`, and `results/v1.0_base_log.jsonl` — **no matching files** on disk (currently `results/` contains `results/dev_log.jsonl`, `results/holdout_log.jsonl`, `results/sweep.csv`, `results/unseen_log.jsonl`).
- **Shorthand bare filenames in docs (`README.md`, `RESULTS.md`, `DECISIONS.md`, `NOTES.md`, `PROGRESS.md`, `QA_PREP.md`, `SUBMISSION_CHECKLIST.md`, `TRAINING.md`, `PUSH_LOG.md`):** several tables/sentences write `synth.jsonl`, `unseen.jsonl`, `holdout.jsonl`, `dev_log.jsonl`, `run_cases.py`, `test_robustness.py`, `stress.py`, or `eval_unseen.py` without their directory prefixes (`data/`, `results/`, `tests/`, `tools/`). No root-level files exist for those shorthand names.
- **`docs/STARTER_README.md`:** mentions placeholder example names `my_agent.py`, `file.py`, `results.jsonl` (unmodified starter documentation).

## 3. Directory Name & Other Non-Numeric Consistency Notes
- **Fixed stale folder references:** replaced `cd ps1-anticipatory-commerce` with `cd IIT` in `README.md`, `SUBMISSION_CHECKLIST.md`, `TRAINING.md`, `VIDEO_SCRIPT.md`, and `ps1-anticipatory-commerce/` with `IIT/` in `README_RUN.md`.
- **Historical log entry left untouched:** `PUSH_LOG.md` line 33 retains `cd E:\Software\IIT\ps1-anticipatory-commerce` as part of an earlier checkpoint log.
- **Reported numeric/version discrepancies (numbers not edited in source docs):**
  - `PROGRESS.md` line 9 records `ABSTRACT.md (436 words)`, whereas `PROGRESS.md` line 46 and `SUBMISSION_CHECKLIST.md` line 5 state `431` words (actual `ABSTRACT.md` is `431` words).
  - `README_RUN.md` line 5 and `SUBMISSION_CHECKLIST.md` line 21 record verification on `Python 3.12.10`; current local execution is on `Python 3.14.0` (Python 3.9 syntax/AST checked).
  - `demo/index.html` line 223 previously displayed `Active CONFIG (v0.2-safe)` instead of `v1.0-safe` (updated in `demo/index.html`).
