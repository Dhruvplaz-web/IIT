# How to Run Tests, Evaluation, and Demo

All commands run from `ps1-anticipatory-commerce/` using the Python standard library only (no external packages).

> **Python Version Note:** Verified on **Python 3.12.10** (`py -0p` found no Python 3.9 binary on this machine, so Python 3.9 runtime execution is **UNVERIFIED**; Python 3.9 syntax/AST compatibility is verified statically).

## Windows / Cross-Platform Plain Python Commands (per Makefile Target)
GNU `make` is not installed by default on Windows. Use either `python tasks.py <target>` or these exact commands:

| Makefile Target | Exact Plain Python Command(s) |
|---|---|
| `make train` | `python build_lexicon.py && python build_priors.py && python synth.py && python train_risk.py && python tools/sweep.py` |
| `make test` | `python tests/run_cases.py` and `python tests/test_robustness.py` |
| `make check` | `python tools/check_filters.py` |
| `make eval` | `python -c "import os; os.makedirs('results', exist_ok=True)"` then `python evaluate.py --agent agent.py --log results/dev_log.jsonl` |
| `make stress` | `python tools/stress.py` |
| `make unseen` | `python -c "import os; os.makedirs('results', exist_ok=True)"` then `python tools/eval_unseen.py --log results/unseen_log.jsonl` |
| `make demo` | `python demo/server.py --port 8080` (open `http://127.0.0.1:8080`) |
| `make all` | Runs `train`, `test`, `eval`, `stress`, `unseen` (`python tasks.py all`) |

## Analysis Helpers
```bash
python tools/loss_report.py
python tools/budget_sweep.py
```
