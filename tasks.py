"""Cross-platform stdlib task runner mirroring Makefile targets."""
import os
import subprocess
import sys

TARGETS = {
    "train": [
        [sys.executable, "build_lexicon.py"],
        [sys.executable, "build_priors.py"],
        [sys.executable, "synth.py"],
        [sys.executable, "train_risk.py"],
        [sys.executable, "tools/sweep.py"],
    ],
    "test": [
        [sys.executable, "tests/run_cases.py"],
        [sys.executable, "tests/test_robustness.py"],
    ],
    "check": [[sys.executable, "tools/check_filters.py"]],
    "eval": [[sys.executable, "evaluate.py", "--agent", "agent.py", "--log", "results/dev_log.jsonl"]],
    "stress": [[sys.executable, "tools/stress.py"]],
    "unseen": [[sys.executable, "tools/eval_unseen.py", "--log", "results/unseen_log.jsonl"]],
    "demo": [[sys.executable, "demo/server.py", "--port", "8080"]],
}
TARGETS["all"] = TARGETS["train"] + TARGETS["test"] + TARGETS["eval"] + TARGETS["stress"] + TARGETS["unseen"]


def main() -> int:
    name = sys.argv[1] if len(sys.argv) > 1 else "test"
    if name not in TARGETS:
        print(f"Unknown target {name!r}; choose from: {', '.join(TARGETS)}")
        return 2
    os.makedirs("results", exist_ok=True)
    for cmd in TARGETS[name]:
        rc = subprocess.call(cmd)
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
