# Submission Checklist — Techfest IIT Bombay AgentX Challenge 1

## 1. Google Drive Folder Contents (`submission_package/` + Video)
Collect the following in **one** Google Drive folder before the Round 1 deadline (**30 Nov 2026, 11:59 PM IST**):
1. **`ABSTRACT.md`** (`431` words, `<= 500` word limit): Impact, latency/cost, innovation, and build summary.
2. **`NOTES.md`** (1-page architecture note): Streaming pipeline, confidence/commit separation, quiet-delay lesson, runtime compliance.
3. **`RESULTS.md` & `dev_log.jsonl`**: Public dev-set output from `evaluate.py --agent agent.py --log results/dev_log.jsonl`, plus `unseen`, `synth`, and untuned `holdout` summaries.
4. **`LINKS.txt`**: GitHub repository URL (`https://github.com/Dhruvplaz-web/IIT`, branch `main`, tag `v1.0-safe`) and demo video link.
5. **`agentx_challenge1_demo.mp4`** (`<= 3:00` runtime): Screen recording following `VIDEO_SCRIPT.md` with `python demo/server.py --port 8080`.

## 2. Exact Commands to Regenerate Results (Windows / Linux / macOS)
```bash
cd ps1-anticipatory-commerce
python tasks.py test
python tasks.py check
python tasks.py eval
python tasks.py stress
python tasks.py unseen
python evaluate.py --agent agent.py --log results/dev_log.jsonl
```
*(Note: Executed locally on `Python 3.12.10`. Static AST check passed for Python 3.9 syntax, while runtime execution on an actual Python 3.9 interpreter is `UNVERIFIED` locally.)*

## 3. Manual Pre-Submission Steps Remaining
- [ ] Run live browser UAT on `http://127.0.0.1:8080` (`python demo/server.py --port 8080`) in a regular browser window. *(Automated Playwright/Chrome check was paused due to a local `chrome_devtools` MCP startup failure.)*
- [ ] Record `agentx_challenge1_demo.mp4` (`<= 3:00`) following `VIDEO_SCRIPT.md`, upload it to the Google Drive folder, and paste its link into `submission_package/LINKS.txt`.
- [ ] Upload all `submission_package/` files (`ABSTRACT.md`, `NOTES.md`, `RESULTS.md`, `dev_log.jsonl`, `LINKS.txt`) and `agentx_challenge1_demo.mp4` into one Google Drive folder.
- [ ] Set Google Drive folder sharing to **"Anyone with the link can view"** and paste the folder URL into `LINKS.txt` (optional reference) and the Techfest portal **`Submission Link`** field.
- [ ] **Only the Team Leader** submits the single Google Drive folder link on the Techfest portal before **30 Nov 2026, 11:59 PM IST**.
- [ ] Review `QA_PREP.md` (noting items labeled `Engineering estimate, not measured`) and `DECISIONS.md` before Q&A / Finals (16–18 Dec 2026).
