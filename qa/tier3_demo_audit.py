"""Tier 3 QA audit for T2 demo portal (3.1 flows, 3.2 DOM/a11y, 3.3 friction, 3.4 server security)."""
import base64
import json
import os
from pathlib import Path
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent import Agent  # noqa: E402
from evaluate import Tools  # noqa: E402


def http_raw(port, raw_bytes, timeout=5):
    s = socket.create_connection(("127.0.0.1", port), timeout=timeout)
    s.settimeout(timeout)
    s.sendall(raw_bytes)
    chunks = []
    try:
        while True:
            d = s.recv(4096)
            if not d:
                break
            chunks.append(d)
    except socket.timeout:
        pass
    finally:
        s.close()
    raw = b"".join(chunks)
    if not raw:
        return None, {}, ""
    head, _, body = raw.partition(b"\r\n\r\n")
    lines = head.decode("utf-8", errors="replace").splitlines()
    code = int(lines[0].split(" ", 2)[1]) if lines and len(lines[0].split(" ")) >= 2 else None
    hdrs = {}
    for l in lines[1:]:
        if ":" in l:
            k, v = l.split(":", 1)
            hdrs[k.strip().lower()] = v.strip()
    return code, hdrs, body.decode("utf-8", errors="replace")


def http_get_local(port, path):
    s = socket.create_connection(("127.0.0.1", port), timeout=3)
    s.sendall(f"GET {path} HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n".encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        d = s.recv(4096)
        if not d:
            break
        buf += d
    head, _, body = buf.partition(b"\r\n\r\n")
    cl = None
    for line in head.decode(errors="replace").splitlines():
        if line.lower().startswith("content-length:"):
            cl = int(line.split(":", 1)[1].strip())
    if cl is not None:
        while len(body) < cl:
            d = s.recv(4096)
            if not d:
                break
            body += d
        body = body[:cl]
    s.close()
    return int(head.split(b" ", 2)[1]), body.decode("utf-8", errors="replace")


class CDP:
    def __init__(self, ws_url):
        host_port, path = ws_url.replace("ws://", "").split("/", 1)
        host, port = host_port.split(":")
        self.sock = socket.create_connection((host, int(port)), timeout=15)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET /{path} HTTP/1.1\r\nHost: {host_port}\r\nUpgrade: websocket\r\n"
            f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            buf += self.sock.recv(4096)
        self.msg_id = 0
        self.events = []

    def _send_frame(self, text):
        data = text.encode("utf-8")
        mask = os.urandom(4)
        header = bytearray([0x81])
        n = len(data)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", n))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", n))
        header.extend(mask)
        self.sock.sendall(bytes(header) + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def _recv_exact(self, n):
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise RuntimeError("ws closed")
            buf.extend(chunk)
        return bytes(buf)

    def _recv_frame(self):
        chunks = []
        while True:
            b1, b2 = self._recv_exact(2)
            fin = (b1 & 0x80) != 0
            opcode = b1 & 0x0F
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            if b2 & 0x80:
                mask = self._recv_exact(4)
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(self._recv_exact(length)))
            else:
                payload = self._recv_exact(length)
            if opcode == 0x8:
                raise RuntimeError("ws close")
            if opcode == 0x9:
                continue
            chunks.append(payload)
            if fin:
                return b"".join(chunks).decode("utf-8")

    def call(self, method, params=None):
        self.msg_id += 1
        cid = self.msg_id
        self._send_frame(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self._recv_frame())
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg.get("result", {})
            self.events.append(msg)

    def eval(self, expr):
        r = self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True})
        if "exceptionDetails" in r:
            raise RuntimeError(r["exceptionDetails"])
        return r.get("result", {}).get("value")


def wcag_contrast(hex1, hex2):
    def lum(h):
        h = h.lstrip("#")
        rgb = [int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    l1, l2 = lum(hex1), lum(hex2)
    return round((max(l1, l2) + 0.05) / (min(l1, l2) + 0.05), 2)


def run_browser_audits(port=8093, dbg=19243):
    t_cold0 = time.perf_counter()
    srv = subprocess.Popen([sys.executable, str(ROOT / "demo" / "server.py"), "--port", str(port)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    prof = tempfile.mkdtemp(prefix="qa_cdp_")
    chr_proc = None
    try:
        cold_ms = None
        for _ in range(50):
            try:
                c, _ = http_get_local(port, "/api/health")
                if c == 200:
                    cold_ms = round((time.perf_counter() - t_cold0) * 1000, 1)
                    break
            except Exception:
                time.sleep(0.05)

        chr_proc = subprocess.Popen([
            CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
            f"--remote-debugging-port={dbg}", "--remote-allow-origins=*",
            f"--user-data-dir={prof}", "--window-size=1280,800",
            f"http://127.0.0.1:{port}/"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        ws_url = None
        for _ in range(60):
            try:
                c, body = http_get_local(dbg, "/json/list")
                if c == 200:
                    for t in json.loads(body):
                        if t.get("type") == "page":
                            ws_url = t["webSocketDebuggerUrl"]
                            break
                if ws_url:
                    break
            except Exception:
                time.sleep(0.1)

        cdp = CDP(ws_url)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call("Log.enable")
        cdp.call("Accessibility.enable")
        time.sleep(0.7)

        # 3.1 Static HTML/JS ID & duplicate ID check + AX tree + heading order + touch targets + routes
        html_src = (ROOT / "demo" / "index.html").read_text(encoding="utf-8")
        js_ids = set(re.findall(r'getElementById\("([^"]+)"\)', html_src))
        dom_info = cdp.eval(f"""(() => {{
            const jsIds = {json.dumps(sorted(js_ids))};
            const missingIds = jsIds.filter(id => !document.getElementById(id));
            const allIds = Array.from(document.querySelectorAll('[id]')).map(e => e.id);
            const dupIds = allIds.filter((id, i) => allIds.indexOf(id) !== i);
            const headings = Array.from(document.querySelectorAll('h1,h2,h3,h4')).map(h => h.tagName);
            const landmarks = {{
                header: document.querySelectorAll('header').length,
                nav: document.querySelectorAll('nav').length,
                main: document.querySelectorAll('main').length,
                aside: document.querySelectorAll('aside').length,
            }};
            const liveRegions = Array.from(document.querySelectorAll('[aria-live]')).map(e => e.id + ':' + e.getAttribute('aria-live'));
            const tabs = Array.from(document.querySelectorAll('.nav-tab')).map(t => ({{
                text: t.textContent.trim(),
                role: t.getAttribute('role'),
                ariaSelected: t.getAttribute('aria-selected'),
                ariaCurrent: t.getAttribute('aria-current'),
            }}));
            return {{
                lang: document.documentElement.lang,
                title: document.title,
                hasViewport: !!document.querySelector('meta[name=viewport]'),
                missingIds, dupIds, headings, landmarks, liveRegions, tabs,
                micDisabled: document.getElementById('micBtn')?.disabled,
                micTitle: document.getElementById('micBtn')?.title,
            }};
        }})()""")

        ax = cdp.call("Accessibility.getFullAXTree")
        interactive_no_name = []
        for n in ax.get("nodes", []):
            role = (n.get("role") or {}).get("value")
            if role in ("button", "textbox", "combobox", "link") and not n.get("ignored"):
                nm = ((n.get("name") or {}).get("value") or "").strip()
                if not nm:
                    interactive_no_name.append(n.get("backendDOMNodeId"))

        # Check all routes direct + history back/forward + unknown hash
        route_checks = {}
        for r in ["catalogue", "benchmarks", "robustness", "how", "cost", "live", "nonexistent_hash"]:
            cdp.eval(f"window.location.hash = '#{r}'")
            time.sleep(0.35)
            vis = cdp.eval("[...document.querySelectorAll('.view-panel')].filter(e => !e.hidden).map(e => e.id)")
            route_checks[r] = vis
        cdp.eval("window.history.back()")
        time.sleep(0.25)
        hist_back = cdp.eval("window.location.hash")
        cdp.eval("window.history.forward()")
        time.sleep(0.25)
        hist_fwd = cdp.eval("window.location.hash")

        # Main preset flow + Agent equality check
        cdp.eval("window.location.hash = '#live'")
        time.sleep(0.3)
        cdp.eval("document.querySelector('[data-preset=\"correction\"]').click()")
        time.sleep(4.2)
        corr_dom = cdp.eval("""({
            banner: document.getElementById('bannerTitle')?.textContent,
            agentHtml: document.getElementById('agentResult')?.innerText,
            baseHtml: document.getElementById('baseProd')?.innerText,
            timelineLen: document.querySelectorAll('#activityFeed .activity-item').length,
        })""")
        py_agent = Agent(Tools())
        py_agent.start("qa-match")
        for w in "show me charcoal Loomsy tee, actually switch to white extra large below 1.2k".split():
            py_agent.observe(w)
        py_fin = py_agent.finish()

        # Edge UI interactions: empty, 2000-char, rapid double-click, switch tab mid-stream, reload
        cdp.eval("document.getElementById('queryInput').value = ''; document.getElementById('queryInput').dispatchEvent(new Event('input'))")
        time.sleep(0.2)
        empty_banner = cdp.eval("document.getElementById('bannerTitle')?.textContent")

        cdp.eval(f"document.getElementById('queryInput').value = {'\"' + ('black ' * 333).strip() + '\"'}; document.getElementById('streamBtn').click(); document.getElementById('streamBtn').click()")
        time.sleep(0.4)
        cdp.eval("window.location.hash = '#benchmarks'")
        time.sleep(0.4)
        bench_rows = cdp.eval("document.querySelectorAll('#benchmarksContent tbody tr').length")

        # XSS payload test in live queryInput and catalogue query
        cdp.eval("window.location.hash = '#live'")
        time.sleep(0.2)
        xss1 = "<img src=x onerror=window.__xss=1> <script>window.__xss=2</script>"
        cdp.eval(f"document.getElementById('queryInput').value = {json.dumps(xss1)}; document.getElementById('queryInput').dispatchEvent(new Event('input'))")
        time.sleep(0.5)
        cdp.eval("window.location.hash = '#catalogue'")
        time.sleep(0.4)
        cdp.eval(f"document.getElementById('catQuery').value = {json.dumps(xss1)}; document.getElementById('catQuery').dispatchEvent(new Event('input'))")
        time.sleep(0.5)
        xss_state = cdp.eval("({xss: window.__xss, tokenText: document.getElementById('tokenStream')?.innerText})")

        # Keyboard focus test + mobile touch target sizes
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": True})
        time.sleep(0.3)
        touch_issues = cdp.eval("""(() => {
            const small = [];
            for (const el of document.querySelectorAll('a, button, input, select')) {
                const r = el.getBoundingClientRect();
                if (r.width > 0 && r.height > 0 && (r.height < 44 || r.width < 44)) {
                    small.push({tag: el.tagName, id: el.id || el.textContent.trim().slice(0,20), w: Math.round(r.width), h: Math.round(r.height)});
                }
            }
            return {smallCount: small.length, sample: small.slice(0, 8), overflow390: document.documentElement.scrollWidth > window.innerWidth};
        })()""")

        # 200% zoom simulation (viewport 640x400 representing 1280x800 at 200% zoom)
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 640, "height": 400, "deviceScaleFactor": 2, "mobile": False})
        time.sleep(0.3)
        zoom200_overflow = cdp.eval("document.documentElement.scrollWidth > window.innerWidth")

        # Server stopped mid-session test
        cdp.call("Emulation.setDeviceMetricsOverride", {"width": 1280, "height": 800, "deviceScaleFactor": 1, "mobile": False})
        cdp.eval("window.location.hash = '#live'")
        time.sleep(0.2)
        srv.terminate()
        srv.wait(timeout=5)
        cdp.eval("document.querySelector('[data-preset=\"plain\"]').click()")
        time.sleep(0.6)
        offline_banner = cdp.eval("document.getElementById('bannerTitle')?.textContent + ' | ' + document.getElementById('bannerTrace')?.textContent")

        errs = [e for e in cdp.events if e.get("method") in ("Runtime.exceptionThrown", "Log.entryAdded")]
        cdp.sock.close()

        # Check CSS reduced motion
        has_reduced_motion = "prefers-reduced-motion" in html_src
        contrasts = {
            "text_on_elevated": wcag_contrast("#111111", "#FFFFFF"),
            "text_on_surface": wcag_contrast("#111111", "#F4F4F5"),
            "muted_on_elevated": wcag_contrast("#52525B", "#FFFFFF"),
            "muted_on_surface": wcag_contrast("#52525B", "#F4F4F5"),
            "white_on_accent": wcag_contrast("#FFFFFF", "#002FA7"),
            "accent_on_soft": wcag_contrast("#002FA7", "#E8EEFF"),
            "ok_on_okbg": wcag_contrast("#15803D", "#DCFCE7"),
            "warn_on_warnbg": wcag_contrast("#B45309", "#FEF3C7"),
        }

        return {
            "cold_start_ms": cold_ms,
            "dom_a11y": dom_info,
            "interactive_missing_ax_name": interactive_no_name,
            "routes": route_checks,
            "history_back_fwd": (hist_back, hist_fwd),
            "correction_final_matches_agent": py_fin in (corr_dom.get("agentHtml") or ""),
            "py_agent_fin": py_fin,
            "empty_banner": empty_banner,
            "bench_rows": bench_rows,
            "xss_state": xss_state,
            "mobile_touch_issues": touch_issues,
            "zoom_200_overflow": zoom200_overflow,
            "offline_error_ui": offline_banner,
            "has_prefers_reduced_motion": has_reduced_motion,
            "wcag_contrasts": contrasts,
            "console_events_after_stop": errs,
        }
    finally:
        if chr_proc:
            chr_proc.terminate()
            chr_proc.wait(timeout=5)
        if srv.poll() is None:
            srv.terminate()
            srv.wait(timeout=5)
        shutil.rmtree(prof, ignore_errors=True)


def run_security_and_friction(port=8094):
    import demo.server as ds
    srv = subprocess.Popen([sys.executable, str(ROOT / "demo" / "server.py"), "--port", str(port)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for _ in range(40):
            try:
                c, _ = http_get_local(port, "/api/health")
                if c == 200:
                    break
            except Exception:
                time.sleep(0.1)

        # Port in use test
        try:
            p_dup = subprocess.run([sys.executable, str(ROOT / "demo" / "server.py"), "--port", str(port)], capture_output=True, text=True, timeout=2.5)
            port_in_use = (p_dup.returncode, p_dup.stderr.strip().splitlines()[-1] if p_dup.stderr.strip() else "")
        except subprocess.TimeoutExpired:
            port_in_use = ("TIMEOUT_ALLOWED_DUPLICATE_BIND", "Windows SO_REUSEADDR lets a second server bind same port silently")

        # Traversal & verbs & headers
        sec = {"bind_host": ds.CONFIG["host"]}
        for pth in ["/../agent.py", "/%2e%2e/evaluate.py", "/demo/server.py", "/..\\agent.py"]:
            sec[f"get_{pth}"] = http_get_local(port, pth)[0]

        for verb in ["HEAD", "OPTIONS", "PUT", "DELETE", "PATCH"]:
            c, _, _ = http_raw(port, f"{verb} /api/health HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n".encode(), timeout=2)
            sec[f"verb_{verb}"] = c

        # Headers check
        _, hdrs_root, _ = http_raw(port, f"GET / HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n".encode())
        _, hdrs_api, _ = http_raw(port, f"GET /api/health HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\n\r\n".encode())
        sec["headers_root"] = hdrs_root
        sec["headers_api"] = hdrs_api

        # Weird POST bodies
        for lbl, payload in [
            ("text_list", json.dumps({"text": ["black", "shoes"]}).encode()),
            ("text_num", json.dumps({"text": 12345}).encode()),
            ("text_null", json.dumps({"text": None}).encode()),
            ("text_obj", json.dumps({"text": {"a": 1}}).encode()),
            ("lone_surrogate", b'{"text": "\\ud800"}'),
            ("deep_100k_json", b'{"text":' + b'[' * 2000 + b'1' + b']' * 2000 + b'}'),
            ("cl_huge", None),
        ]:
            if lbl == "cl_huge":
                c, _, b = http_raw(port, f"POST /api/simulate HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nContent-Length: 999999999999\r\nConnection: close\r\n\r\n{{}}".encode(), timeout=1.5)
            else:
                c, _, b = http_raw(port, f"POST /api/simulate HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nContent-Length: {len(payload)}\r\nConnection: close\r\n\r\n".encode() + payload, timeout=3)
            sec[f"post_{lbl}"] = (c, b[:120] if b else "")

        # 10 MB body test
        big = b'{"text":"' + b'a' * (10 * 1024 * 1024) + b'"}'
        c_10m, _, b_10m = http_raw(port, f"POST /api/simulate HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nContent-Length: {len(big)}\r\nConnection: close\r\n\r\n".encode() + big, timeout=8)
        sec["post_10mb"] = (c_10m, len(b_10m))

        # Slow-loris test: open socket sending partial headers, hold 10s while another client gets 200
        sl_sock = socket.create_connection(("127.0.0.1", port), timeout=15)
        sl_sock.sendall(b"GET /api/health HTTP/1.1\r\nHost: 127.0.0.1\r\n")
        time.sleep(10.0)
        c_conc, _ = http_get_local(port, "/api/health")
        sl_sock.close()
        sec["concurrent_during_slowloris_10s"] = c_conc
        c_hi, _, b_hi = http_raw(port, f"POST /api/simulate HTTP/1.1\r\nHost: 127.0.0.1:{port}\r\nConnection: close\r\nContent-Length: 36\r\n\r\n{{\"text\":\"hi\\r\\nX-Injected: yes\"}}".encode(), timeout=3)
        sec["post_header_injection"] = (c_hi, len(b_hi))
        sec["port_in_use"] = port_in_use
        return sec
    finally:
        srv.terminate()
        srv.wait(timeout=5)


if __name__ == "__main__":
    res = {
        "browser_3_1_3_2": run_browser_audits(),
        "server_sec_3_3_3_4": run_security_and_friction(),
    }
    Path(ROOT / "qa" / "tier3_results.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(res, indent=2, ensure_ascii=False)[:4000])