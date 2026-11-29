.PHONY: train test check eval stress unseen demo all

train:
	python build_lexicon.py
	python build_priors.py
	python synth.py
	python train_risk.py
	python tools/sweep.py

test:
	python tests/run_cases.py
	python tests/test_robustness.py

check:
	python tools/check_filters.py

eval:
	python -c "import os; os.makedirs('results', exist_ok=True)"
	python evaluate.py --agent agent.py --log results/dev_log.jsonl

stress:
	python tools/stress.py

unseen:
	python -c "import os; os.makedirs('results', exist_ok=True)"
	python tools/eval_unseen.py --log results/unseen_log.jsonl

demo:
	python demo/server.py --port 8080

all: train test eval stress unseen
