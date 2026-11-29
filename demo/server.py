"""Stdlib HTTP demo server for Anticipatory Commerce (AgentX Challenge 1).

Serves demo/index.html and streams word-by-word requests through the exact
Agent class evaluated by evaluate.py alongside BaselineAgent.
Python 3.9 compatible, standard library only.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sys
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent import Agent  # noqa: E402
import commit_policy  # noqa: E402
from evaluate import BaselineAgent, Tools  # noqa: E402

CONFIG = {
    "host": "127.0.0.1",
    "port": 8080,
    "html_path": ROOT / "demo" / "index.html",
    "slot_keys": ("category", "colour", "size", "brand", "max_price"),
}


def simulate_request(text: str, gate_mode: str = "config") -> Dict[str, object]:
    """Replay text word-by-word through Agent and BaselineAgent."""
    words = [w for w in text.strip().split() if w]
    orig_enable = commit_policy.CONFIG["ENABLE_EARLY_COMMIT"]
    orig_quiet = commit_policy.CONFIG["QUIET_DELAY"]
    try:
        if gate_mode == "gate_on":
            commit_policy.CONFIG["ENABLE_EARLY_COMMIT"] = True
            commit_policy.CONFIG["QUIET_DELAY"] = 3
        elif gate_mode == "gate_off":
            commit_policy.CONFIG["ENABLE_EARLY_COMMIT"] = False

        agent_tools = Tools()
        agent = Agent(agent_tools)
        agent.start("demo-req")

        # Separate Tools observer only for UI candidate-count telemetry
        probe_tools = Tools()

        steps: List[dict] = []
        committed_word = None
        committed_pid = None
        prev_slots: Dict[str, object] = {k: None for k in CONFIG["slot_keys"]}

        for idx, word in enumerate(words, 1):
            out = agent.observe(word) or {}
            state = agent.tracker.state() if agent.tracker is not None else {}
            slots_raw = state.get("slots", {})
            slot_detail = {}
            active_filters = {}
            corrections = []
            for k in CONFIG["slot_keys"]:
                val, conf = slots_raw.get(k, (None, 0.0))
                slot_detail[k] = {"value": val, "confidence": round(float(conf), 2)}
                if val is not None:
                    active_filters[k] = val
                if prev_slots[k] is not None and val != prev_slots[k]:
                    corrections.append({"slot": k, "from": prev_slots[k], "to": val})
                prev_slots[k] = val

            if active_filters:
                candidates = len(probe_tools.search("", active_filters, k=2000))
            else:
                candidates = 1074

            if out.get("commit") and committed_pid is None:
                committed_pid = out["commit"]
                committed_word = idx

            steps.append({
                "index": idx,
                "word": word,
                "slots": slot_detail,
                "corrections": corrections,
                "candidates": candidates,
                "number_open": bool(state.get("number_open", False)),
                "recent_correction": bool(state.get("recent_correction", False)),
                "words_since_change": int(state.get("words_since_change", 0)),
                "searches_so_far": agent_tools.searches,
                "commit": out.get("commit"),
                "trace": agent.commit_traces[-1] if out.get("commit") and agent.commit_traces else None,
            })

        final_pid = agent.finish() or committed_pid
        final_product = None
        if final_pid:
            # Look up full product record via counted probe_tools
            hits = probe_tools.search(
                final_pid,
                {k: v for k, v in prev_slots.items() if v is not None},
                k=10,
            )
            if not hits:
                hits = probe_tools.search(final_pid, {}, k=10)
            for h in hits:
                if h["product_id"] == final_pid:
                    final_product = h
                    break
            if final_product is None and hits:
                final_product = hits[0]

        # Run BaselineAgent side-by-side
        base_tools = Tools()
        base = BaselineAgent(base_tools)
        base.start("demo-base")
        for word in words:
            base.observe(word)
        base_pid = base.finish()
        base_product = None
        if base_pid:
            bhits = probe_tools.search(base_pid, {}, k=10)
            for h in bhits:
                if h["product_id"] == base_pid:
                    base_product = h
                    break

        return {
            "words": words,
            "total_words": len(words),
            "gate_active": bool(commit_policy.CONFIG["ENABLE_EARLY_COMMIT"]),
            "quiet_delay": int(commit_policy.CONFIG["QUIET_DELAY"]),
            "steps": steps,
            "committed_word": committed_word,
            "committed_pid": committed_pid,
            "traces": list(agent.commit_traces),
            "final_pid": final_pid,
            "final_product": final_product,
            "searches": agent_tools.searches,
            "baseline": {
                "final_pid": base_pid,
                "final_product": base_product,
                "searches": base_tools.searches,
                "waited_words": len(words),
            },
        }
    finally:
        commit_policy.CONFIG["ENABLE_EARLY_COMMIT"] = orig_enable
        commit_policy.CONFIG["QUIET_DELAY"] = orig_quiet


class DemoHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        _ = (format, args)

    def _send_json(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            html = CONFIG["html_path"].read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        if path == "/api/health":
            self._send_json(200, {
                "status": "ok",
                "enable_early_commit": bool(commit_policy.CONFIG["ENABLE_EARLY_COMMIT"]),
                "quiet_delay": int(commit_policy.CONFIG["QUIET_DELAY"]),
                "min_slots_filled": int(commit_policy.CONFIG["MIN_SLOTS_FILLED"]),
                "use_priors": bool(commit_policy.CONFIG["USE_PRIORS"]),
            })
            return
        self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        if path != "/api/simulate":
            self._send_json(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "invalid content-length"})
            return
        if length < 0:
            self._send_json(400, {"error": "invalid content-length"})
            return
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            req = json.loads(raw.decode("utf-8"))
        except ValueError:
            self._send_json(400, {"error": "invalid json"})
            return
        if not isinstance(req, dict):
            self._send_json(400, {"error": "json body must be an object"})
            return
        raw_text = req.get("text", "")
        text = "" if raw_text is None else str(raw_text)
        raw_mode = req.get("gate_mode", "config")
        gate_mode = "config" if raw_mode is None else str(raw_mode)
        result = simulate_request(text, gate_mode=gate_mode)
        self._send_json(200, result)


def main() -> None:
    ap = argparse.ArgumentParser(description="Run Anticipatory Commerce demo server.")
    ap.add_argument("--host", default=CONFIG["host"])
    ap.add_argument("--port", type=int, default=CONFIG["port"])
    args = ap.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), DemoHandler)
    print(f"Serving demo on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
