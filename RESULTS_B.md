# Person B Baseline & Verification Results (`feat/b-lite`)

Recorded on `2026-11-29` from branch `main` (release tag `v1.0-safe`) on `feat/b-lite`.

## Baseline (`v1.0-safe`, before edits)

| Check | Dataset | Score | Accuracy | Wrong Commits | Earliness | Searches/Req | Latency |
|---|---|---:|---:|---:|---:|---:|---|
| `python evaluate.py --agent agent.py` | `dev.jsonl` (300) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.08 ms/word (p95 0.06 ms) |
| `python tools/stress.py` | `synth.jsonl` (1800) | 39.8 | 0.994 | 0 | 0.0% | 1.00 | 0.38 ms/word (p95 1.78 ms) |
| `python tools/eval_unseen.py` | `unseen.jsonl` (220) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.10 ms/word (p95 0.08 ms) |

## Post-Change Verification (`feat/b-lite`, after robustness, demo, and doc updates)

| Check | Dataset / Scope | Score / Result | Accuracy | Wrong Commits | Searches/Req |
|---|---|---|---:|---:|---:|
| `python tests/run_cases.py` | 10 cases | 10/10 PASS | — | — | — |
| `python tests/test_robustness.py` | 6 test functions (incl. isolated edge cases + fresh-agent state reset) | 6/6 PASS | — | — | — |
| `python evaluate.py --agent agent.py` | `dev.jsonl` (300) | 40.0 | 1.000 | 0 | 1.00 |
| `python tools/stress.py` | `synth.jsonl` (1800) | 39.8 | 0.994 | 0 | 1.00 |
| `python tools/eval_unseen.py` | `unseen.jsonl` (220) | 40.0 | 1.000 | 0 | 1.00 |
| Demo smoke test (`demo/server.py` + `demo/index.html`) | `/`, `/index.html`, `/api/health`, `/api/simulate` (4 categories) + 404/400 | 200 OK / expected | — | — | — |
