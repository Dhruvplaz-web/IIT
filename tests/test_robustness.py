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
    empty_pid = agent.finish()
    assert isinstance(empty_pid, str) and empty_pid.startswith("P")

    # Individual edge-case requests: empty word, punctuation-only, emoji,
    # 200-char word, Devanagari, and repeated words
    isolated_cases = {
        "empty-word": ["", "   "],
        "punctuation-only": ["...", "?!,", "---", "()[]"],
        "emoji": ["🔥", "👟", "✨", "🔥👟✨"],
        "word-200-chars": ["a" * 200],
        "devanagari": ["काला", "जूते", "₹1500"],
        "repeated-words": ["black"] * 12 + ["shoes"] * 8,
    }
    for req_id, req_words in isolated_cases.items():
        agent.start(req_id)
        for w in req_words:
            out = agent.observe(w)
            assert isinstance(out, dict), f"{req_id} observe({w!r}) returned {out!r}"
        pid = agent.finish()
        assert isinstance(pid, str) and pid.startswith("P"), f"{req_id} finish returned {pid!r}"

    # Combined odd inputs inside one request
    odd_words = [
        "", "   ", "...", "?!,", "🔥👟✨", "x" * 200, "x" * 5000,
        "काला", "जूते", "₹1500", "black", "black", "black",
        "running", "shoes", "size", "9",
    ]
    agent.start("odd-1")
    for w in odd_words:
        out = agent.observe(w)
        assert isinstance(out, dict)
    pid = agent.finish()
    assert isinstance(pid, str) and pid.startswith("P")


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
    reused_tools = Tools()
    reused = Agent(reused_tools)

    # Request A fills every slot and populates search_cache / words / searches_used
    req_a_words = ["red", "Tanaro", "kurta", "size", "M", "under", "1500"]
    reused.start("req-a")
    for w in req_a_words:
        reused.observe(w)
    _ = reused.finish()

    # Request B on the reused agent must match a brand-new fresh agent identically
    req_b_words = ["black", "Pacevo", "running", "shoes", "size", "9"]
    reused.start("req-b")
    out_reused = [reused.observe(w) for w in req_b_words]
    fin_reused = reused.finish()
    searches_reused = reused.searches_used

    fresh_tools = Tools()
    fresh = Agent(fresh_tools)
    fresh.start("req-b")
    out_fresh = [fresh.observe(w) for w in req_b_words]
    fin_fresh = fresh.finish()
    searches_fresh = fresh.searches_used

    assert out_reused == out_fresh
    assert fin_reused == fin_fresh
    assert searches_reused == searches_fresh
    assert out_reused[-1]["filters"]["brand"] == "Pacevo"
    assert out_reused[-1]["filters"]["max_price"] is None

    # Determinism: running the same words twice on the reused agent produces identical results
    reused.start("req-b-repeat")
    out_repeat = [reused.observe(w) for w in req_b_words]
    fin_repeat = reused.finish()
    assert out_repeat == out_reused
    assert fin_repeat == fin_reused

    # start() also clears error/commit flags from a prior request
    reused.safe_disable_early_commit = True
    reused.committed_id = "P9999"
    reused.correction_since_commit = True
    reused.commit_traces = ["stale"]
    reused.start("req-c")
    assert reused.safe_disable_early_commit is False
    assert reused.committed_id is None
    assert reused.correction_since_commit is False
    assert reused.commit_traces == []
    assert reused.words == []
    assert reused.searches_used == 0
    assert reused.search_cache == {}
    assert reused.last_searched_key is None
    out_c = [reused.observe(w) for w in req_a_words]
    fin_c = reused.finish()

    fresh2 = Agent(Tools())
    fresh2.start("req-c")
    assert out_c == [fresh2.observe(w) for w in req_a_words]
    assert fin_c == fresh2.finish()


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


def test_parser_regression_bugs() -> None:
    from parsing import Tracker

    # 1. Early size-cue return resets open number ("one ... size 7 ... 1899" -> 1899, not 1900)
    t1 = Tracker()
    for w in ["need", "one", "black", "running", "shoes", "size", "7", "1899", "budget"]:
        t1.update(w)
    s1 = t1.finalize()["slots"]
    assert s1["size"][0] == "7", f"expected size 7, got {s1['size']}"
    assert s1["max_price"][0] == 1899, f"expected max_price 1899, got {s1['max_price']}"

    # 2. Letter size match clears size_cue_ttl so trailing number does not clobber size
    t2 = Tracker()
    for w in ["yellow", "tshirt", "size", "L", "saat", "sau", "se", "kam"]:
        t2.update(w)
    s2 = t2.finalize()["slots"]
    assert s2["size"][0] == "L", f"expected size L, got {s2['size']}"
    assert s2["max_price"][0] == 700, f"expected max_price 700, got {s2['max_price']}"

    # 3. Huge >308-digit integer never raises OverflowError or wipes existing slots
    agent = Agent(Tools())
    agent.start("huge-digits")
    for w in ["black", "running", "shoes", "9" * 400]:
        out = agent.observe(w)
        assert isinstance(out, dict)
    pid = agent.finish()
    assert isinstance(pid, str) and pid.startswith("P")
    assert agent.tracker.state()["slots"]["colour"][0] == "black"
    assert agent.tracker.state()["slots"]["category"][0] == "running shoes"


def test_100k_filler_stream_latency() -> None:
    tools = Tools()
    agent = Agent(tools)
    t0 = time.perf_counter()
    agent.start("filler-100k")
    for _ in range(100000):
        agent.observe("filler")
    pid = agent.finish()
    elapsed_s = time.perf_counter() - t0
    assert isinstance(pid, str) and pid.startswith("P")
    assert elapsed_s < 5.0, f"100k repeated filler stream too slow: {elapsed_s:.2f}s"

    # Also verify unique unknown 100k tokens finish well under 5s
    t1 = time.perf_counter()
    agent.start("filler-100k-uniq")
    for i in range(100000):
        agent.observe(f"zxq{i:06d}")
    pid2 = agent.finish()
    elapsed_uniq_s = time.perf_counter() - t1
    assert isinstance(pid2, str) and pid2.startswith("P")
    assert elapsed_uniq_s < 5.0, f"100k unique filler stream too slow: {elapsed_uniq_s:.2f}s"


def test_cached_search_keys_query_and_filters() -> None:
    class _TieTools:
        def __init__(self):
            self.calls = []

        def search(self, query="", filters=None, k=10):
            self.calls.append((query, dict(filters or {}), k))
            if "leather" in query:
                return [{"product_id": "P_LEATHER"}, {"product_id": "P_PLAIN"}]
            return [{"product_id": "P_PLAIN"}, {"product_id": "P_LEATHER"}]

    t = _TieTools()
    agent = Agent(t)
    agent.start("cache-tie")
    same_filters = {"category": "casual shoes", "colour": "black"}
    h1 = agent._cached_search("black casual shoes", same_filters)
    h2 = agent._cached_search("leather black casual shoes", same_filters)
    h1_again = agent._cached_search("black   casual shoes", same_filters)
    assert h1[0]["product_id"] == "P_PLAIN"
    assert h2[0]["product_id"] == "P_LEATHER"
    assert h1_again[0]["product_id"] == "P_PLAIN"
    assert len(t.calls) == 2


def test_decide_risk_veto_blocks_search() -> None:
    import commit_policy

    saved = dict(commit_policy.CONFIG)
    try:
        commit_policy.CONFIG["ENABLE_EARLY_COMMIT"] = True
        commit_policy.CONFIG["QUIET_DELAY"] = 1
        commit_policy.CONFIG["MIN_SLOTS_FILLED"] = 2
        commit_policy.CONFIG["USE_PRIORS"] = False
        commit_policy.CONFIG["USE_RISK_MODEL"] = True
        commit_policy.CONFIG["RISK_VETO_THRESHOLD"] = 0.50

        state = {
            "slots": {
                "category": ("casual shoes", 1.0),
                "colour": ("black", 1.0),
                "size": (None, 0.0),
                "brand": (None, 0.0),
                "max_price": (None, 0.0),
            },
            "number_open": False,
            "recent_correction": False,
            "words_since_change": 2,
            "cue_pending": False,
            "trailing_hedge": False,
            "slots_changed_since_search": True,
            "cached_hits": None,
            "risk_prob": 0.90,
        }
        assert commit_policy.decide(state, position=4, searches_used=0) == "wait"

        tools = Tools()
        agent = Agent(tools)
        agent.start("veto-prefix")
        for w in ["black", "casual", "shoes", "hello", "world"]:
            out = agent.observe(w)
            assert "commit" not in (out or {})
        assert tools.searches == 0, f"expected 0 observe searches under veto, got {tools.searches}"
    finally:
        commit_policy.CONFIG.clear()
        commit_policy.CONFIG.update(saved)


def test_demo_server_hardening() -> None:
    import http.client
    import threading
    from demo.server import DemoHandler, _DemoHTTPServer

    server = _DemoHTTPServer(("127.0.0.1", 0), DemoHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        def post(raw: bytes) -> int:
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request("POST", "/api/simulate", body=raw, headers={"Content-Type": "application/json"})
            resp = conn.getresponse()
            resp.read()
            conn.close()
            return resp.status

        assert post(b'{"text": "black running shoes"}') == 200
        assert post(b"x" * 70000) == 413
        assert post(b'{"text": "\xff"}') == 400
        assert post(b'{"text": "\\ud800"}') == 400
        assert post((b"[" * 2500) + (b"]" * 2500)) == 400
        assert post(('{"text": "' + ("a" * 2001) + '"}').encode("utf-8")) == 400

        # Duplicate bind on active port must fail rather than silently stealing
        failed = False
        try:
            dup = _DemoHTTPServer(("127.0.0.1", port), DemoHandler)
            dup.server_close()
        except OSError:
            failed = True
        assert failed, "duplicate bind on occupied port unexpectedly succeeded"
    finally:
        server.shutdown()
        server.server_close()


def test_phase4_language_classes_and_no_fp() -> None:
    from parsing import Tracker, _fuzzy_lookup

    # Hyphenated sizes resolve cleanly via split
    t1 = Tracker()
    for w in ["red", "extra-large", "jacket"]:
        t1.update(w)
    assert t1.finalize()["slots"]["size"][0] == "XL"

    # Extended negation ("skip", "without", "avoid") blocks the following colour
    t2 = Tracker()
    for w in ["navy", "shirt", "skip", "olive"]:
        t2.update(w)
    assert t2.finalize()["slots"]["colour"][0] == "navy"

    # Damerau transposition (len >= 6, score >= 0.83) resolves cleanly while common/catalogue words do not FP
    assert _fuzzy_lookup("jacekt")[:2] == ("category", "jackets")
    assert _fuzzy_lookup("loomys")[:2] == ("brand", "Loomsy")
    for non_match in ("pick", "wala", "holds", "hood", "park", "pulse", "side"):
        assert _fuzzy_lookup(non_match) is None, f"unexpected fuzzy match on {non_match}"


def main() -> int:
    tests = [
        test_observe_never_raises,
        test_odd_inputs_and_empty_finish,
        test_1000_word_request_and_latency,
        test_no_state_leak_and_determinism,
        test_category_fallback_never_none,
        test_no_runtime_import_of_roadmap,
        test_parser_regression_bugs,
        test_100k_filler_stream_latency,
        test_cached_search_keys_query_and_filters,
        test_decide_risk_veto_blocks_search,
        test_demo_server_hardening,
        test_phase4_language_classes_and_no_fp,
    ]
    for fn in tests:
        fn()
        print(f"[PASS] {fn.__name__}")
    print(f"\nPassed {len(tests)}/{len(tests)} robustness tests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
