"""Loss breakdown report from results/dev_log.jsonl."""
import json
from pathlib import Path
import sys
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CONFIG = {
    "log_path": ROOT / "results" / "dev_log.jsonl",
    "dev_path": ROOT / "dev.jsonl",
    "w_correct": 0.4,
    "w_early": 0.6,
    "p_wrong": 1.0,
    "p_waste": 0.02,
    "top_worst": 15,
}


def main() -> int:
    with CONFIG["log_path"].open(encoding="utf-8") as fh:
        logs = [json.loads(line) for line in fh if line.strip()]
    with CONFIG["dev_path"].open(encoding="utf-8") as fh:
        dev_map: Dict[str, dict] = {
            r["id"]: r for r in (json.loads(line) for line in fh if line.strip())
        }

    n = len(logs)
    lost_final = 0.0
    lost_wrong = 0.0
    lost_early = 0.0
    lost_waste = 0.0
    rows: List[tuple] = []

    for r in logs:
        lf = 0.0 if r["correct"] else CONFIG["w_correct"]
        lw = CONFIG["p_wrong"] * r["wrong_commits"]
        oracle = r.get("oracle_share") or 0.0
        le = CONFIG["w_early"] * max(0.0, oracle - r["early_share"]) if r["correct"] else CONFIG["w_early"] * oracle
        lws = CONFIG["p_waste"] * min(r["wasted"], 10)
        tot_loss = lf + lw + le + lws
        lost_final += lf
        lost_wrong += lw
        lost_early += le
        lost_waste += lws
        rows.append((tot_loss, r["id"], r.get("tags", []), oracle, r["early_share"], r["wasted"], dev_map.get(r["id"], {}).get("words", [])))

    scale = 100.0 / n
    print(f"Loss breakdown across {n} requests (points out of 100):")
    print(f"  Wrong final answers : {lost_final * scale:.2f} pts ({sum(1 for r in logs if not r['correct'])} requests)")
    print(f"  Wrong commits       : {lost_wrong * scale:.2f} pts ({sum(r['wrong_commits'] for r in logs)} commits)")
    print(f"  Missed early commits: {lost_early * scale:.2f} pts (mean oracle={sum((r.get('oracle_share') or 0) for r in logs)/n:.1%})")
    print(f"  Wasted searches     : {lost_waste * scale:.2f} pts ({sum(r['wasted'] for r in logs)} wasted)")

    rows.sort(key=lambda x: -x[0])
    print(f"\nWorst {CONFIG['top_worst']} requests by lost points:")
    for loss, rid, tags, oracle, early, wasted, words in rows[: CONFIG["top_worst"]]:
        print(f"  [{rid}] loss={100*loss:.1f} oracle={oracle:.1%} early={early:.1%} wasted={wasted} tags={tags}")
        print(f"    words: {' '.join(words)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
