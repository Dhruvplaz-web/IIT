# How to Run Tests, Evaluation, and Demo

All commands run from the `ps1-anticipatory-commerce/` directory using Python 3.9+ (standard library only, no external dependencies).

## 1. Unit, Robustness & Offline Filter Checks
```bash
python tests/run_cases.py
python tests/test_robustness.py
python tools/check_filters.py
```

## 2. Synthetic Stress & Unseen-Wording Benchmarks
```bash
python tools/stress.py        # 1,800 synthetic requests (data/synth.jsonl)
python tools/eval_unseen.py   # 220 unseen-wording requests (data/unseen.jsonl)
```

## 3. Competition Dev Evaluation & Loss Analysis
```bash
python -c "import os; os.makedirs('results', exist_ok=True)"
python evaluate.py --agent agent.py --log results/dev_log.jsonl
python tools/loss_report.py
```
Or via `Makefile`:
```bash
make test
make check
make eval
```

## 4. Rebuild Offline Artifacts & Sweeps (Optional)
```bash
python build_lexicon.py       # regenerates lexicon.py from catalogue.csv
python build_priors.py        # regenerates priors.json from catalogue.csv
python synth.py               # regenerates data/synth.jsonl (seed=42)
python tools/build_unseen.py  # regenerates data/unseen.jsonl (seed=101)
python tools/sweep.py         # re-runs 72-config sweep into results/sweep.csv
python tools/budget_sweep.py  # compares budgets 0, 1, 2, 3, 5
```

## 5. Interactive Web Demo
```bash
python demo/server.py --port 8080
```
Then open `http://127.0.0.1:8080` in a browser.
