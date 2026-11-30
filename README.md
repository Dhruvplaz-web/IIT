# Anticipatory Commerce (`v1.0.1`) — Techfest IIT Bombay AgentX Challenge 1

A zero-dependency, Python 3.9+ standard-library streaming shopping agent that recovers five structured product filters (`category`, `colour`, `size`, `brand`, `max_price`) one word at a time across plain English, Hindi-English code-mixed requests, mid-sentence corrections, late constraints, negations, hyphenated sizes, and typos, while keeping early commitment gated so wrong commits stay **0** (`0.01–0.02 ms/word` CPU latency).

## Results Summary (`v1.0.1`, `ENABLE_EARLY_COMMIT = False`)

| Version | Dataset | Score | Accuracy | Wrong Commits | Earliness | Searches/Req | Mean / p95 Latency |
|---|---|---:|---:|---:|---:|---:|---|
| Baseline (`BaselineAgent`) | `dev.jsonl` (300) | 20.0 | 0.527 | 0 | 0.0% | 1.53 | 0.00 / 0.00 ms/word |
| `v1.0-safe` | `dev.jsonl` (300) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.05 / 0.03 ms/word |
| `v1.0-safe` | `data/synth.jsonl` (1,800) | 39.8 | 0.994 | 0 | 0.0% | 1.00 | 0.07 / 0.79 ms/word |
| `v1.0-safe` | `data/unseen.jsonl` (220) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.06 / 0.03 ms/word |
| `v1.0-safe` (initial holdout snapshot) | `data/holdout.jsonl` (100) | 37.2 | 0.940 | 0 | 0.0% | 1.19 | 0.14 / 1.16 ms/word |
| **Current (`dev`, used in dev)** | `dev.jsonl` (300) | **40.0** | **1.000** | **0** | 0.0% | **1.00** | **0.02 / 0.04 ms/word** |
| **Current (`validate`, odd `dev`)** | `dev.jsonl` (odd 150) | **40.0** | **1.000** | **0** | 0.0% | **1.00** | **0.01 / 0.03 ms/word** |
| **Current (`unseen`, used in dev)** | `data/unseen.jsonl` (220) | **40.0** | **1.000** | **0** | 0.0% | **1.00** | **0.01 / 0.02 ms/word** |
| **Current (`synth`, used in dev)** | `data/synth.jsonl` (1,800) | **40.0** | **1.000** | **0** | 0.0% | **1.00** | **0.02 / 0.03 ms/word** |
| **Current (`holdout`, guided parser fixes)** | `data/holdout.jsonl` (100) | **39.0** | **0.980** | **0** | 0.0% | **1.11** | **0.01 / 0.02 ms/word** |
| Same generator, new `seed=4242` (not independent) | temp `300` (`fallback-off-portal` `34.8`/`0.880` vs new) | **37.9** | **0.953** | **0** | 0.0% | **1.11** | **0.03 / 0.06 ms/word** |

> **Provenance & Early-Commit Note:** `dev.jsonl`, `data/synth.jsonl`, and `data/unseen.jsonl` were *used during development*, and `data/holdout.jsonl` was *used to guide parser fixes, no longer an independent estimate* (zero FPs verified across all 4 request sets and all 304 `catalogue.csv` title/description words after tightening `dl_min_ratio=0.83, dl_fuzzy_min_len=5`). See `DECISIONS.md` / `RESULTS.md` for Phase 5 / R2 re-decision details.

## Architecture

```text
  word_t ──▶ [ Agent.observe(word_t) ] ──▶ [ Tracker.update(word_t) ]
                     │                           ├─ Normalize (₹, /-, 1.5k, hyphen sizes/numbers)
                     │                           ├─ Longest-match slots & cues (lexicon.py)
                     │                           ├─ Incremental English/Hindi numbers (capped <=12 digits)
                     │                           └─ Corrections, extended negations, Damerau fuzzy (LRU)
                     ▼
             [ commit_policy.decide ]
               ├─ Risk veto first -> closed number -> quiet delay -> cues/hedge -> slot conf
               ├─ Optional priors check (priors.json, USE_PRIORS=True)
               └─ Counted search uniqueness & slot check (ENABLE_EARLY_COMMIT=False default)
                     │
                     ▼  (at finish())
             [ Agent._cached_search ] ──▶ self.tools.search(query, filters, k=3)
                                            └─ Keyed by (query_tokens, filters); confidence fallback
```

## Quick Start & Windows Notes
```bash
cd ps1-anticipatory-commerce
python tasks.py test
python tasks.py check
python tasks.py eval
python tasks.py stress
python tasks.py unseen
python evaluate.py --agent agent.py --data data/holdout.jsonl --no-baseline --log results/holdout_log.jsonl
python tasks.py demo   # starts http://127.0.0.1:8080 6-tab portal
```
- **Windows CLI note:** starter `evaluate.py:103` splits `--agent` on `:`, so invoke with relative paths (`--agent agent.py`) rather than drive-letter `C:\...` paths.

## Rules Compliance
- **Python 3.9+ standard library only:** Zero third-party runtime dependencies or external CDNs. Verified at runtime on **Python 3.12.10**; actual Python 3.9 runtime execution is **UNVERIFIED** on this machine (checked statically via `ast` with `feature_version=(3, 9)`).
- **Counted lookups:** Every runtime product lookup flows through `self.tools.search(...)`; `priors.json` stores integer subset counts only (`2,542` subsets).
- **Zero runtime test-data reads:** `dev.jsonl` and `data/*.jsonl` are never opened at runtime.
- **Unmodified starter files:** `evaluate.py`, `search.py`, `catalogue.csv`, and `dev.jsonl` remain untouched (`git diff v1.0-safe` empty).
