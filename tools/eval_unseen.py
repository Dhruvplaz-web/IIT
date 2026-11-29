"""Evaluate an agent on data/unseen.jsonl in evaluate.py's format."""
import argparse
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import evaluate  # noqa: E402

CONFIG = {
    "data_path": ROOT / "data" / "unseen.jsonl",
}


def main() -> int:
    ap = argparse.ArgumentParser(description="Evaluate agent on unseen wording set.")
    ap.add_argument("--agent", default="agent.py")
    ap.add_argument("--data", default=str(CONFIG["data_path"]))
    ap.add_argument("--log", help="write one JSON line per request here")
    args = ap.parse_args()

    with open(args.data, encoding="utf-8") as fh:
        requests = [json.loads(line) for line in fh if line.strip()]

    results, per_word = evaluate.run(evaluate.load_agent(args.agent), requests)
    s = evaluate.summarise(results)

    print(f"agent               {args.agent}")
    print(f"requests            {s['requests']}   ({Path(args.data).name})")
    print(f"accuracy            {s['accuracy']:.3f}")
    print(f"wrong commits       {s['wrong_commits']} in {s['requests_with_wrong_commit']} requests")
    print(f"earliness           {s['early_words']:.2f} words before the end ({s['early_share']:.1%} of the request)")
    print(f"searches/request    {s['searches']:.2f}   (wasted {s['wasted']:.2f})")
    ms = sorted(per_word)
    print(f"latency             {1000 * statistics.mean(ms):.2f} ms/word, p95 {1000 * ms[int(.95 * (len(ms) - 1))]:.2f} ms")
    print(f"SCORE               {s['score']:.1f}")

    tags = sorted({t for r in results for t in r["tags"]}) + ["plain"]
    print("\nby tag              n    accuracy  wrong  earliness  score")
    for tag in tags:
        rows = [r for r in results if (tag in r["tags"]) or (tag == "plain" and not r["tags"])]
        if rows:
            t = evaluate.summarise(rows)
            print(f"  {tag:17} {t['requests']:4}    {t['accuracy']:.3f}   {t['wrong_commits']:4}    {t['early_share']:6.1%}  {t['score']:6.1f}")

    fa = evaluate.filter_accuracy(results)
    if fa:
        print(f"\nfilters reported at last word ({fa[0]} requests):")
        print("  " + "  ".join(f"{k} {v:.2f}" for k, v in fa[1].items()))

    # Print sample failures for Phase 2 diagnostics
    fails = [r for r in results if not r["correct"]]
    if fails:
        print(f"\nSample failures ({len(fails)} total):")
        req_map = {r["id"]: r for r in requests}
        for r in fails[:15]:
            orig = req_map[r["id"]]
            print(f"  [{r['id']}] tags={r['tags']} | {orig['text']}")
            print(f"    reported={r['filters_reported']} | gold={r['filters_gold']}")

    if args.log:
        log_path = Path(args.log)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("w", encoding="utf-8") as fh:
            for r in results:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"\nper-request results: {args.log}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
