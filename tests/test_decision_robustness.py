"""Decision-mode robustness tests with ENABLE_EARLY_COMMIT temporarily ON."""
import logging
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent import Agent  # noqa: E402
import commit_policy  # noqa: E402
from evaluate import Tools  # noqa: E402


class _BrokenTracker:
    def update(self, word):
        raise RuntimeError("simulated parser crash")

    def finalize(self):
        raise RuntimeError("simulated finalize crash")


def _with_early_commit_on(fn):
    saved = dict(commit_policy.CONFIG)
    try:
        commit_policy.CONFIG["ENABLE_EARLY_COMMIT"] = True
        commit_policy.CONFIG["QUIET_DELAY"] = 1
        commit_policy.CONFIG["MIN_SLOTS_FILLED"] = 2
        commit_policy.CONFIG["MAX_SEARCHES"] = 3
        commit_policy.CONFIG["MAX_WASTED_SEARCHES_PER_REQUEST"] = 2
        commit_policy.CONFIG["MAX_COMMITS_PER_REQUEST"] = 1
        commit_policy.CONFIG["USE_PRIORS"] = True
        commit_policy.CONFIG["BLOCK_MARKER_PREFIX"] = True
        fn()
    finally:
        commit_policy.CONFIG.clear()
        commit_policy.CONFIG.update(saved)


def test_early_observe_never_raises() -> None:
    def _run():
        logging.disable(logging.CRITICAL)
        try:
            agent = Agent(Tools(), tracker_factory=_BrokenTracker)
            agent.start("early-err")
            assert agent.observe("black") is None
            assert agent.safe_disable_early_commit is True
            _ = agent.finish()
        finally:
            logging.disable(logging.NOTSET)

    _with_early_commit_on(_run)


def test_early_one_commit_max() -> None:
    def _run():
        agent = Agent(Tools())
        agent.start("early-one-commit")
        words = [
            "need", "navy", "Loomsy", "dress", "size", "S", "under", "1600",
            "for", "office", "oops", "make", "it", "red", "dress", "please", "thanks",
        ]
        commits = []
        for idx, w in enumerate(words, 1):
            out = agent.observe(w) or {}
            if out.get("commit"):
                commits.append((idx, out["commit"]))
        assert len(commits) <= 1, f"expected at most 1 commit, got {commits}"
        fin = agent.finish()
        assert isinstance(fin, str) and fin.startswith("P")

    _with_early_commit_on(_run)


def test_early_finish_never_none_with_filter() -> None:
    def _run():
        agent = Agent(Tools())
        agent.start("early-impossible")
        for w in ["pink", "Sonquil", "running", "shoes", "size", "9", "under", "50", "please"]:
            agent.observe(w)
        fin = agent.finish()
        assert fin is not None and fin.startswith("P")

    _with_early_commit_on(_run)


def test_early_start_resets_and_deterministic() -> None:
    def _run():
        words_a = ["need", "blue", "Pacevo", "running", "shoes", "size", "9", "under", "4000", "thanks"]
        words_b = ["black", "Tanaro", "casual", "shirt", "size", "M", "under", "1500", "please"]

        a1 = Agent(Tools())
        a1.start("det-1")
        outs_a1 = [a1.observe(w) for w in words_a]
        fin_a1 = a1.finish()

        # Corrupt flags manually before calling start() on next request
        a1.safe_disable_early_commit = True
        a1.committed_id = "P9999"
        a1._committed_filters = {"category": "fake"}
        a1.correction_since_commit = True
        a1.start("det-2")
        assert a1.committed_id is None
        assert a1._committed_filters is None
        assert a1.correction_since_commit is False
        assert a1.safe_disable_early_commit is False
        assert a1.search_cache == {}
        assert a1.searches_used == 0
        outs_b_reused = [a1.observe(w) for w in words_b]
        fin_b_reused = a1.finish()

        a2 = Agent(Tools())
        a2.start("det-2")
        outs_b_fresh = [a2.observe(w) for w in words_b]
        fin_b_fresh = a2.finish()
        assert outs_b_reused == outs_b_fresh
        assert fin_b_reused == fin_b_fresh

        a2.start("det-1")
        assert [a2.observe(w) for w in words_a] == outs_a1
        assert a2.finish() == fin_a1

    _with_early_commit_on(_run)


def main() -> int:
    tests = [
        test_early_observe_never_raises,
        test_early_one_commit_max,
        test_early_finish_never_none_with_filter,
        test_early_start_resets_and_deterministic,
    ]
    for fn in tests:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\nPassed {len(tests)}/{len(tests)} decision robustness tests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
