"""Tier 4 QA load & robustness benchmark (4.1 Agent throughput/memory, 4.2 Server concurrency, 4.3 RSS/threads)."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import http.client
import json
from pathlib import Path
import random
import subprocess
import sys
import time
import tracemalloc

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from agent import Agent  # noqa: E402
from evaluate import Tools  # noqa: E402


def percentile(sorted_vals, pct):
    if not sorted_vals:
        return 0.0
    idx = min(len(sorted_vals) - 1, int(pct * (len(sorted_vals) - 1)))
    return sorted_vals[idx]


def run_4_1_agent_throughput() -> dict:
    dev_reqs = [json.loads(l) for l in (ROOT / "dev.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    synth_reqs = [json.loads(l) for l in (ROOT / "data" / "synth.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]

    # Total runtime on dev + synth
    agent = Agent(Tools())
    t_ds0 = time.perf_counter()
    for req in dev_reqs + synth_reqs:
        agent.start(req["id"])
        for w in req["words"]:
            agent.observe(w)
        agent.finish()
    dev_plus_synth_s = time.perf_counter() - t_ds0

    # 1,000,000 words through observe() cycling dev requests
    word_times = []
    total_words = 0
    idx = 0
    t_1m0 = time.perf_counter()
    while total_words < 1_000_000:
        req = dev_reqs[idx % len(dev_reqs)]
        agent.start(f"m-{idx}")
        for w in req["words"]:
            t0 = time.perf_counter()
            agent.observe(w)
            word_times.append((time.perf_counter() - t0) * 1000.0)
            total_words += 1
            if total_words >= 1_000_000:
                break
        agent.finish()
        idx += 1
    total_1m_s = time.perf_counter() - t_1m0
    word_times.sort()

    # 5,000 start()/finish() cycles under tracemalloc
    tracemalloc.start()
    snap_base = tracemalloc.take_snapshot()
    max_cache_size = 0
    for i in range(5000):
        req = dev_reqs[i % len(dev_reqs)]
        agent.start(f"tm-{i}")
        for w in req["words"]:
            agent.observe(w)
        agent.finish()
        max_cache_size = max(max_cache_size, len(agent.search_cache))
    cur_bytes, peak_bytes = tracemalloc.get_traced_memory()
    snap_end = tracemalloc.take_snapshot()
    tracemalloc.stop()
    diff_kb = round(sum(s.size_diff for s in snap_end.compare_to(snap_base, "lineno")) / 1024.0, 2)

    return {
        "dev_plus_synth_reqs": len(dev_reqs) + len(synth_reqs),
        "dev_plus_synth_s": round(dev_plus_synth_s, 3),
        "words_1m_count": total_words,
        "words_1m_total_s": round(total_1m_s, 3),
        "mean_ms": round(sum(word_times) / len(word_times), 4),
        "p95_ms": round(percentile(word_times, 0.95), 4),
        "p99_ms": round(percentile(word_times, 0.99), 4),
        "max_ms": round(word_times[-1], 4),
        "cycles_5000_tracemalloc_diff_kb": diff_kb,
        "cycles_5000_peak_mb": round(peak_bytes / (1024 * 1024), 2),
        "max_search_cache_per_req": max_cache_size,
    }


def get_process_rss_kb(pid: int) -> int:
    out = subprocess.check_output(
        ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
        text=True, errors="replace"
    ).strip()
    if not out or "No tasks" in out:
        return -1
    # Last field like "45,120 K"
    mem_str = out.split(",")[-1].strip().strip('"').replace(",", "").replace(" K", "")
    return int(mem_str)


def run_4_2_and_4_3_server_load(port=8096) -> dict:
    srv = subprocess.Popen([sys.executable, str(ROOT / "demo" / "server.py"), "--port", str(port)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        for _ in range(50):
            try:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
                conn.request("GET", "/api/health")
                r = conn.getresponse()
                r.read()
                conn.close()
                if r.status == 200:
                    break
            except Exception:
                time.sleep(0.1)

        rss_start_kb = get_process_rss_kb(srv.pid)
        plain_body = json.dumps({"text": "I would like dark blue Kudova trainers uk 9 below two thousand"}).encode("utf-8")

        def hit_once(ep):
            t0 = time.perf_counter()
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            try:
                if ep == "/api/simulate":
                    conn.request("POST", ep, body=plain_body, headers={"Content-Type": "application/json"})
                else:
                    conn.request("GET", ep)
                resp = conn.getresponse()
                data = resp.read()
                dt = (time.perf_counter() - t0) * 1000.0
                return resp.status, dt, data
            except Exception as exc:
                return 0, (time.perf_counter() - t0) * 1000.0, repr(exc).encode()
            finally:
                conn.close()

        # Byte-identical concurrency test on /api/simulate (25 parallel)
        with ThreadPoolExecutor(max_workers=25) as ex:
            futs = [ex.submit(hit_once, "/api/simulate") for _ in range(50)]
            sim_bodies = [f.result() for f in futs]
        uniq_bodies = {b for st, _, b in sim_bodies if st == 200}
        sim_errors = sum(1 for st, _, _ in sim_bodies if st != 200)

        endpoints = ["/api/health", "/api/simulate", "/api/metrics", "/api/catalogue"]
        load_table = {}
        first_p95_gt_1s = None
        for ep in endpoints:
            load_table[ep] = {}
            for conc in [1, 5, 10, 25, 50]:
                # Run 15s window per concurrency
                stop_at = time.perf_counter() + 15.0
                lats = []
                errs = 0
                ok = 0

                def worker():
                    nonlocal errs, ok
                    local_lats = []
                    local_errs = 0
                    local_ok = 0
                    while time.perf_counter() < stop_at:
                        st, dt, _ = hit_once(ep)
                        local_lats.append(dt)
                        if st == 200:
                            local_ok += 1
                        else:
                            local_errs += 1
                    return local_ok, local_errs, local_lats

                with ThreadPoolExecutor(max_workers=conc) as ex:
                    for lok, lerr, ll in ex.map(lambda _: worker(), range(conc)):
                        ok += lok
                        errs += lerr
                        lats.extend(ll)
                lats.sort()
                p95 = round(percentile(lats, 0.95), 2)
                if p95 > 1000.0 and first_p95_gt_1s is None:
                    first_p95_gt_1s = (ep, conc, p95)
                load_table[ep][str(conc)] = {
                    "reqs": ok + errs,
                    "rps": round((ok + errs) / 15.0, 1),
                    "error_rate": round(errs / max(1, ok + errs), 4),
                    "p50_ms": round(percentile(lats, 0.50), 2),
                    "p95_ms": p95,
                    "p99_ms": round(percentile(lats, 0.99), 2),
                }

        # 2,000 requests RSS growth check
        rss_mid_kb = get_process_rss_kb(srv.pid)
        with ThreadPoolExecutor(max_workers=10) as ex:
            list(ex.map(lambda i: hit_once("/api/simulate" if i % 2 == 0 else "/api/catalogue"), range(2000)))
        rss_end_kb = get_process_rss_kb(srv.pid)

        # Kill and restart recovery check
        srv.terminate()
        srv.wait(timeout=5)
        srv2 = subprocess.Popen([sys.executable, str(ROOT / "demo" / "server.py"), "--port", str(port)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        recovered = False
        for _ in range(40):
            try:
                st, _, _ = hit_once("/api/health")
                if st == 200:
                    recovered = True
                    break
            except Exception:
                time.sleep(0.1)
        srv2.terminate()
        srv2.wait(timeout=5)

        return {
            "concurrent_simulate_unique_bodies": len(uniq_bodies),
            "concurrent_simulate_errors": sim_errors,
            "load_15s_matrix": load_table,
            "first_p95_gt_1000ms": first_p95_gt_1s,
            "rss_start_kb": rss_start_kb,
            "rss_after_load_kb": rss_mid_kb,
            "rss_after_2000_more_kb": rss_end_kb,
            "rss_growth_mb": round((rss_end_kb - rss_start_kb) / 1024.0, 2),
            "restart_recovery_200": recovered,
        }
    finally:
        if srv.poll() is None:
            srv.terminate()
            srv.wait(timeout=5)


if __name__ == "__main__":
    out = {
        "4.1_agent_throughput": run_4_1_agent_throughput(),
        "4.2_4.3_server_load": run_4_2_and_4_3_server_load(),
    }
    Path(ROOT / "qa" / "tier4_results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=2))
