# Submission Checklist — Techfest IIT Bombay AgentX Challenge 1

## Google Drive Submission Folder Contents
1. **Abstract (`ABSTRACT.md`):** Exported/pasted <= 500-word abstract covering impact, latency/cost, innovation, and build summary.
2. **1-Page Architecture Note (`NOTES.md`):** Streaming pipeline, confidence/commit separation, quiet-delay lesson, runtime compliance, credits.
3. **Code Repository Link:** Git repository on branch `feat/v1.0` tagged `v1.0-safe` (with `lexicon.py`, `priors.json`, `data/synth.jsonl`, `data/unseen.jsonl` committed).
4. **Public Dev Results Log (`results/dev_log.jsonl`):** Per-request JSONL output from `evaluate.py --agent agent.py --log results/dev_log.jsonl` (plus `RESULTS.md` summary tables).
5. **Demo Video (`agentx_challenge1_demo.mp4`):** 3-minute screen recording following `VIDEO_SCRIPT.md` using `python demo/server.py --port 8080`.

## Exact Commands to Regenerate Every Result
```bash
cd ps1-anticipatory-commerce
python -c "import os; os.makedirs('results', exist_ok=True)"
python tests/run_cases.py
python tests/test_robustness.py
python tools/check_filters.py
python tools/stress.py
python tools/eval_unseen.py
python evaluate.py --agent agent.py --log results/dev_log.jsonl
python tools/loss_report.py
python tools/budget_sweep.py
```

## Pre-Upload Final Checks
- [ ] Only the Team Leader submits the Google Drive link on the Techfest portal before **30 Nov 2026, 11:59 PM IST**.
- [ ] Verify Drive folder sharing is set to "Anyone with the link can view".
- [ ] Review all items marked `VERIFY` in `QA_PREP.md` and entries in `DECISIONS.md` before Q&A / pitch.
