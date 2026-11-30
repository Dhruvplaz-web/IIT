"""Stdlib HTTP demo server for Anticipatory Commerce (AgentX Challenge 1).

Serves demo/index.html and streams word-by-word requests through the exact
Agent class evaluated by evaluate.py alongside BaselineAgent.
Python 3.9 compatible, standard library only.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import sys
from typing import Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent import Agent  # noqa: E402
import commit_policy  # noqa: E402
from evaluate import BaselineAgent, Tools  # noqa: E402

CONFIG = {
    "host": "127.0.0.1",
    "port": 8080,
    "max_body_bytes": 65536,
    "max_text_chars": 2000,
    "html_path": ROOT / "demo" / "index.html",
    "static_facts_path": ROOT / "demo" / "static_facts.json",
    "slot_keys": ("category", "colour", "size", "brand", "max_price"),
    "metric_logs": (
        ("dev", "results/dev_log.jsonl", True),
        ("unseen", "results/unseen_log.jsonl", True),
        ("holdout", "results/holdout_log.jsonl", True),
    ),
}

CATALOGUE_FIELDS = (
    "product_id",
    "title",
    "brand",
    "category",
    "colour",
    "size",
    "price",
    "description",
)
CATALOGUE_ITEMS: List[dict] = sorted(
    [
        {k: p.get(k, "") for k in CATALOGUE_FIELDS}
        for p in Tools().search("", {}, k=5000)
    ],
    key=lambda item: str(item.get("product_id", "")),
)
CATALOGUE_SIZE = len(CATALOGUE_ITEMS)
CATALOGUE_FACETS: Dict[str, object] = {
    "categories": sorted({str(p["category"]) for p in CATALOGUE_ITEMS if str(p["category"]).strip()}),
    "brands": sorted({str(p["brand"]) for p in CATALOGUE_ITEMS if str(p["brand"]).strip()}),
    "colours": sorted({str(p["colour"]) for p in CATALOGUE_ITEMS if str(p["colour"]).strip()}),
    "sizes": sorted({str(p["size"]) for p in CATALOGUE_ITEMS if str(p["size"]).strip()}),
    "price_min": min((int(p["price"]) for p in CATALOGUE_ITEMS), default=0),
    "price_max": max((int(p["price"]) for p in CATALOGUE_ITEMS), default=0),
}


def query_catalogue(query_str: str) -> Tuple[int, dict]:
    """Filter and paginate preloaded CATALOGUE_ITEMS from URL query parameters."""
    params = parse_qs(query_str, keep_blank_values=False)

    def _first(key: str) -> str:
        vals = params.get(key)
        return vals[0].strip() if vals else ""

    page = 1
    per_page = 24
    max_price: Optional[int] = None

    raw_page = _first("page")
    if raw_page != "":
        try:
            page = int(raw_page)
        except ValueError:
            return 400, {"error": "invalid page"}
        if page < 1:
            return 400, {"error": "invalid page"}

    raw_per_page = _first("per_page")
    if raw_per_page != "":
        try:
            per_page = int(raw_per_page)
        except ValueError:
            return 400, {"error": "invalid per_page"}
        if per_page < 1:
            return 400, {"error": "invalid per_page"}
        per_page = min(per_page, 48)

    raw_max_price = _first("max_price")
    if raw_max_price != "":
        try:
            max_price = int(raw_max_price)
        except ValueError:
            return 400, {"error": "invalid max_price"}
        if max_price < 0:
            return 400, {"error": "invalid max_price"}

    q_sub = _first("q").lower()
    want_cat = _first("category").lower()
    want_brand = _first("brand").lower()
    want_colour = _first("colour").lower()
    want_size = _first("size").lower()

    filtered: List[dict] = []
    for item in CATALOGUE_ITEMS:
        if q_sub and q_sub not in str(item.get("title", "")).lower():
            continue
        if want_cat and str(item.get("category", "")).lower() != want_cat:
            continue
        if want_brand and str(item.get("brand", "")).lower() != want_brand:
            continue
        if want_colour and str(item.get("colour", "")).lower() != want_colour:
            continue
        if want_size and str(item.get("size", "")).lower() != want_size:
            continue
        if max_price is not None and int(item.get("price", 0)) > max_price:
            continue
        filtered.append(item)

    start = (page - 1) * per_page
    page_items = filtered[start : start + per_page]
    return 200, {
        "total": len(filtered),
        "page": page,
        "per_page": per_page,
        "items": page_items,
        "facets": CATALOGUE_FACETS,
    }


def _load_static_facts() -> dict:
    path = CONFIG["static_facts_path"]
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return {}


def compute_metrics() -> Dict[str, object]:
    """Read results/*.jsonl logs and static_facts.json without touching runtime data."""
    sets: List[dict] = []
    missing: List[dict] = []
    for name, rel_path, used_for_tuning in CONFIG["metric_logs"]:
        path = ROOT / rel_path
        if not path.exists():
            missing.append({"name": name, "file": rel_path})
            continue
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        n = len(rows)
        if n == 0:
            missing.append({"name": name, "file": rel_path})
            continue
        acc = sum(1 for r in rows if r.get("correct")) / n
        score = (sum(float(r.get("score", 0.0)) for r in rows) / n) * 100.0
        wrong_commits = sum(int(r.get("wrong_commits", 0)) for r in rows)
        searches = sum(float(r.get("searches", 0)) for r in rows) / n
        early_share = sum(float(r.get("early_share", 0.0)) for r in rows) / n

        all_tags = sorted({t for r in rows for t in r.get("tags", [])}) + ["plain"]
        by_tag: Dict[str, dict] = {}
        for tag in all_tags:
            sub = [
                r for r in rows
                if (tag in r.get("tags", [])) or (tag == "plain" and not r.get("tags"))
            ]
            if sub:
                sn = len(sub)
                by_tag[tag] = {
                    "n": sn,
                    "accuracy": round(sum(1 for r in sub if r.get("correct")) / sn, 4),
                    "score": round((sum(float(r.get("score", 0.0)) for r in sub) / sn) * 100.0, 2),
                }

        sets.append({
            "name": name,
            "file": rel_path,
            "n": n,
            "accuracy": round(acc, 4),
            "score": round(score, 2),
            "wrong_commits": wrong_commits,
            "searches": round(searches, 3),
            "early_share": round(early_share, 4),
            "used_for_tuning": bool(used_for_tuning),
            "kind": "measured",
            "by_tag": by_tag,
        })

    return {
        "catalogue_size": CATALOGUE_SIZE,
        "sets": sets,
        "missing": missing,
        "static_facts": _load_static_facts(),
    }


def simulate_request(text: str, gate_mode: str = "config") -> Dict[str, object]:
    """Replay text word-by-word through Agent and BaselineAgent."""
    _ = gate_mode
    words = [w for w in text.strip().split() if w]

    agent_tools = Tools()
    agent = Agent(agent_tools)
    agent.start("demo-req")

    # Separate Tools observer only for UI candidate-count & product-card lookup
    probe_tools = Tools()
    catalogue_by_id = {
        p["product_id"]: p for p in probe_tools.search("", {}, k=max(2000, CATALOGUE_SIZE))
    }

    steps: List[dict] = []
    prev_slots: Dict[str, object] = {k: None for k in CONFIG["slot_keys"]}

    def build_step(
        idx: int,
        word: str,
        state: dict,
        commit_val: object,
        is_final: bool = False,
    ) -> dict:
        slots_raw = state.get("slots", {})
        slot_detail = {}
        active_filters = {}
        corrections = []
        changed_slots = []
        for k in CONFIG["slot_keys"]:
            val, conf = slots_raw.get(k, (None, 0.0))
            slot_detail[k] = {"value": val, "confidence": round(float(conf), 2)}
            if val is not None:
                active_filters[k] = val
            if val != prev_slots[k]:
                changed_slots.append(k)
                if prev_slots[k] is not None:
                    corrections.append({"slot": k, "from": prev_slots[k], "to": val})
            prev_slots[k] = val

        if active_filters:
            candidates = len(probe_tools.search("", active_filters, k=max(2000, CATALOGUE_SIZE)))
        else:
            candidates = len(catalogue_by_id)

        return {
            "index": idx,
            "word": word,
            "slots": slot_detail,
            "changed_slots": changed_slots,
            "corrections": corrections,
            "candidates": candidates,
            "number_open": bool(state.get("number_open", False)),
            "recent_correction": bool(state.get("recent_correction", False)),
            "cue_pending": bool(state.get("cue_pending", False)),
            "trailing_hedge": bool(state.get("trailing_hedge", False)),
            "words_since_change": int(state.get("words_since_change", 0)),
            "searches_so_far": agent_tools.searches,
            "commit": commit_val,
            "final": bool(is_final),
        }

    for idx, word in enumerate(words, 1):
        out = agent.observe(word) or {}
        state = agent.tracker.state() if agent.tracker is not None else {}
        steps.append(build_step(idx, word, state, out.get("commit"), is_final=False))

    final_pid = agent.finish()
    final_product = catalogue_by_id.get(final_pid) if final_pid else None

    if words:
        fin_state = agent.tracker.state() if agent.tracker is not None else {}
        steps.append(build_step(len(words) + 1, "finish()", fin_state, None, is_final=True))

    # Run BaselineAgent side-by-side
    base_tools = Tools()
    base = BaselineAgent(base_tools)
    base.start("demo-base")
    for word in words:
        base.observe(word)
    base_pid = base.finish()
    base_product = catalogue_by_id.get(base_pid) if base_pid else None

    return {
        "words": words,
        "total_words": len(words),
        "catalogue_size": len(catalogue_by_id),
        "gate_active": bool(commit_policy.CONFIG["ENABLE_EARLY_COMMIT"]),
        "quiet_delay": int(commit_policy.CONFIG["QUIET_DELAY"]),
        "steps": steps,
        "final_pid": final_pid,
        "final_product": final_product,
        "searches": agent_tools.searches,
        "baseline_comparison": "match" if final_pid == base_pid else "differs",
        "baseline": {
            "final_pid": base_pid,
            "final_product": base_product,
            "searches": base_tools.searches,
            "waited_words": len(words),
        },
    }


class _DemoHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"

    def server_bind(self) -> None:
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def _has_lone_surrogate(obj) -> bool:
    if isinstance(obj, str):
        try:
            obj.encode("utf-8")
            return False
        except UnicodeEncodeError:
            return True
    if isinstance(obj, dict):
        return any(_has_lone_surrogate(k) or _has_lone_surrogate(v) for k, v in obj.items())
    if isinstance(obj, list):
        return any(_has_lone_surrogate(v) for v in obj)
    return False


class DemoHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        _ = (format, args)

    def _send_json(self, code: int, payload: dict, close_conn: bool = False) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("X-Content-Type-Options", "nosniff")
        if close_conn:
            self.send_header("Connection", "close")
            self.close_connection = True
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        if path in ("/", "/index.html"):
            html = CONFIG["html_path"].read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Length", str(len(html)))
            self.end_headers()
            self.wfile.write(html)
            return
        if path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return
        if path == "/api/health":
            self._send_json(200, {
                "status": "ok",
                "enable_early_commit": bool(commit_policy.CONFIG["ENABLE_EARLY_COMMIT"]),
                "quiet_delay": int(commit_policy.CONFIG["QUIET_DELAY"]),
                "min_slots_filled": int(commit_policy.CONFIG["MIN_SLOTS_FILLED"]),
                "use_priors": bool(commit_policy.CONFIG["USE_PRIORS"]),
                "catalogue_size": CATALOGUE_SIZE,
            })
            return
        if path == "/api/metrics":
            self._send_json(200, compute_metrics())
            return
        if path == "/api/catalogue":
            code, payload = query_catalogue(parsed.query)
            self._send_json(code, payload)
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
        max_bytes = int(CONFIG["max_body_bytes"])
        if length > max_bytes:
            if length <= max_bytes * 4:
                _ = self.rfile.read(length)
            self._send_json(413, {"error": f"request body exceeds {max_bytes} bytes"}, close_conn=True)
            return
        raw = self.rfile.read(length) if length > 0 else b"{}"
        try:
            text_body = raw.decode("utf-8")
        except UnicodeDecodeError:
            self._send_json(400, {"error": "request body must be valid utf-8"})
            return
        try:
            req = json.loads(text_body)
        except (ValueError, RecursionError):
            self._send_json(400, {"error": "invalid or too deeply nested json"})
            return
        if not isinstance(req, dict):
            self._send_json(400, {"error": "json body must be an object"})
            return
        if _has_lone_surrogate(req):
            self._send_json(400, {"error": "invalid unicode surrogate in json"})
            return
        raw_text = req.get("text", "")
        text = "" if raw_text is None else str(raw_text)
        max_chars = int(CONFIG["max_text_chars"])
        if len(text) > max_chars:
            self._send_json(400, {"error": f"request text exceeds {max_chars} character limit"})
            return
        raw_mode = req.get("gate_mode", "config")
        gate_mode = "config" if raw_mode is None else str(raw_mode)
        result = simulate_request(text, gate_mode=gate_mode)
        self._send_json(200, result)


def main() -> None:
    ap = argparse.ArgumentParser(description="Run Anticipatory Commerce demo server.")
    ap.add_argument("--host", default=CONFIG["host"])
    ap.add_argument("--port", type=int, default=CONFIG["port"])
    args = ap.parse_args()
    try:
        server = _DemoHTTPServer((args.host, args.port), DemoHandler)
    except OSError as exc:
        print(
            f"Error: port {args.port} on {args.host} is already in use or cannot be bound ({exc}).",
            file=sys.stderr,
        )
        raise SystemExit(1)
    print(f"Serving demo on http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
