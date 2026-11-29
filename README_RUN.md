# How to Run Tests, Evaluation, and Demo

All commands run from the `ps1-anticipatory-commerce/` directory using Python 3.9+ (standard library only, no external dependencies).

## 1. Unit Tests & Offline Filter Accuracy
```bash
python tests/run_cases.py
python tools/check_filters.py
```

## 2. Synthetic Stress Test (1,800 requests)
```bash
python synth.py          # optional: regenerates data/synth.jsonl (seed=42)
python tools/stress.py   # scores agent.py on data/synth.jsonl
```

## 3. Competition Dev Evaluation
```bash
python evaluate.py --agent agent.py --log results/dev_log.jsonl
```
Or via `Makefile`:
```bash
make test
make check
make eval
```

## 4. Rebuild Offline Artifacts (Optional)
```bash
python build_lexicon.py  # regenerates lexicon.py from catalogue.csv
python build_priors.py   # regenerates priors.json from catalogue.csv
python tools/sweep.py    # re-runs the 72-config grid search into results/sweep.csv
```

## 5. Interactive Web Demo
```bash
python demo/server.py --port 8080
```
Then open `http://127.0.0.1:8080` in a browser.
