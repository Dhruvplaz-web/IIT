.PHONY: eval test check

eval:
	python -c "import os; os.makedirs('results', exist_ok=True)"
	python evaluate.py --agent agent.py --log results/dev_log.jsonl

test:
	python tests/run_cases.py
	python tests/test_robustness.py

check:
	python tools/check_filters.py
