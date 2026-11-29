"""Robustness, crash-proofing, determinism, fallback, and latency test suite."""
import ast
import logging
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent import Agent  # noqa: E402
from evaluate import Tools  # noqa: E402


class _BrokenTracker:
    def update(self, word):
        raise RuntimeError("simulated parser crash")

    def finalize(self):
        raise RuntimeError("simulated finalize crash")


def test_observe_never_raises() -> None:
    logging.disable(logging.CRITICAL)
    try:
        tools = Tools()
        agent = Agent(tools, tracker_factory=_BrokenTracker)
        agent.start("err-1")
        out = agent.observe("black")
        assert out is None, f"expected None on crash, got {out}"
        assert agent.safe_disable_early_commit is True
        res = agent.finish()
        assert res is not None or res is None  # did not raise
    finally:
        logging.disable(logging.NOTSET)


def test_odd_inputs_and_empty_finish() -> None:
    tools = Tools()
    agent = Agent(tools)

    # finish() with zero words
    agent.start("empty")
    assert agent.finish() is not None  # top catalogue item from query-only search

    # empty strings, punctuation, emoji, long words, Devanagari, repeated words
    odd_words = [
        "", "   ", "...", "?!,", "🔥👟✨", "x" * 5000,
        "काला", "जूते", "₹1500", "black", "black", "black",
        "running", "shoes", "size", "9",
    ]
    agent.start("odd-1")
    for w in odd_words:
        out = agent.observe(w)
        assert isinstance(out, dict)
    pid = agent.finish()
    assert pid is not None


def test_1000_word_request_and_latency() -> None:
    tools = Tools()
    agent = Agent(tools)
    words = ["hello"] * 990 + ["Pacevo", "black", "running", "shoes", "size", "9", "under", "4000", "please", "thanks"]
    t0 = time.perf_counter()
    agent.start("long-1000")
    for w in words:
        agent.observe(w)
    pid = agent.finish()
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert pid is not None
    assert elapsed_ms < 2000.0, f"1000-word request too slow: {elapsed_ms:.2f} ms"


def test_no_state_leak_and_determinism() -> None:
    tools = Tools()
    agent = Agent(tools)

    agent.start("req-a")
    for w in ["red", "Tanaro", "kurta", "size", "M", "under", "1500"]:
        agent.observe(w)
    _ = agent.finish()

    # Next request mentions only colour/category; must not inherit brand/size/price from req-a
    req_b_words = ["black", "Pacevo", "running", "shoes", "size", "9"]
    agent.start("req-b1")
    out1 = [agent.observe(w) for w in req_b_words]
    fin1 = agent.finish()

    agent.start("req-b2")
    out2 = [agent.observe(w) for w in req_b_words]
    fin2 = agent.finish()

    assert out1 == out2
    assert fin1 == fin2
    assert out1[-1]["filters"]["brand"] == "Pacevo"
    assert out1[-1]["filters"]["max_price"] is None


def test_category_fallback_never_none() -> None:
    tools = Tools()
    agent = Agent(tools)
    # Impossible combination (Sonquil does not make pink size XXL watches, etc.)
    agent.start("impossible")
    for w in ["pink", "Sonquil", "running", "shoes", "under", "50"]:
        agent.observe(w)
    pid = agent.finish()
    assert pid is not None, "finish() returned None despite valid category filter"


def test_no_runtime_import_of_roadmap() -> None:
    runtime_files = ("agent.py", "parsing.py", "commit_policy.py", "lexicon.py", "evaluate.py")
    for fname in runtime_files:
        tree = ast.parse((ROOT / fname).read_text(encoding="utf-8"), filename=fname)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name != "improvements_roadmap", f"{fname} imports improvements_roadmap"
            elif isinstance(node, ast.ImportFrom):
                assert node.module != "improvements_roadmap", f"{fname} imports from improvements_roadmap"
    assert "improvements_roadmap" not in sys.modules


def main() -> int:
    tests = [
        test_observe_never_raises,
        test_odd_inputs_and_empty_finish,
        test_1000_word_request_and_latency,
        test_no_state_leak_and_determinism,
        test_category_fallback_never_none,
        test_no_runtime_import_of_roadmap,
    ]
    for fn in tests:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\nPassed {len(tests)}/{len(tests)} robustness tests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
