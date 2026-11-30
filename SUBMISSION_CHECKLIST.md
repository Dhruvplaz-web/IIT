# Submission Checklist — Techfest IIT Bombay AgentX Challenge 1

## 1. Google Drive Folder Contents (`submission_package/` + Video)
Collect the following in **one** Google Drive folder before the Round 1 deadline (**30 Nov 2026, 11:59 PM IST**):
1. **`ABSTRACT.md`** (`394` words, `<= 500` word limit): Impact, latency/cost (cost estimate clearly marked), innovation, and build summary.
2. **`NOTES.md`** (1-page architecture note): Streaming pipeline, confidence/commit separation, acceptance check outcome, runtime compliance.
3. **`RESULTS.md` & `dev_log.jsonl`**: Public dev-set output from `evaluate.py --agent agent.py --log results/dev_log.jsonl`, plus `validate`, `unseen`/`synth` (*used during development*), and `holdout` (*used to guide parser fixes, not independent*) summaries (`results/early/final_eval.csv`).
4. **`LINKS.txt`**: GitHub repository URL (`https://github.com/Dhruvplaz-web/IIT`, branch `main` after merging `release/final2`, tag `v1.0.2`) and demo video link.
5. **`agentx_challenge1_demo.mp4`** (`<= 3:00` runtime): Screen recording following `VIDEO_SCRIPT.md` with `python demo/server.py --port 8080`.

## 2. Exact Commands to Regenerate Results (Windows / Linux / macOS)
```bash
cd ps1-anticipatory-commerce
python tests/run_cases.py
python tests/test_robustness.py
python tests/test_decision_robustness.py
python tools/check_filters.py
python tools/stress.py
python tools/eval_unseen.py --log results/unseen_log.jsonl
python evaluate.py --agent agent.py --no-baseline --log results/dev_log.jsonl
python evaluate.py --agent agent.py --data data/holdout.jsonl --no-baseline --log results/holdout_log.jsonl
```
*(Windows note: starter `evaluate.py:103` splits `--agent` on `:`, so pass relative `--agent agent.py` instead of a drive-letter `C:\...` path. Executed locally on `Python 3.12.10`; actual Python 3.9 runtime execution is `UNVERIFIED` locally.)*

## 3. Manual Pre-Submission Steps Remaining
- [ ] Run live browser walkthrough on `http://127.0.0.1:8080` (`python demo/server.py --port 8080`).
- [ ] Merge `release/final2` into `main` cleanly and push `main` + tags.
- [ ] Record `agentx_challenge1_demo.mp4` (`<= 3:00`) following `VIDEO_SCRIPT.md`, upload it to Google Drive, and fill `submission_package/LINKS.txt`.
- [ ] Set Google Drive folder sharing to **"Anyone with the link can view"** and have **only the Team Leader** submit the Drive folder link on the Techfest portal before **30 Nov 2026, 11:59 PM IST**.
