# Anticipatory Commerce (`v1.0.1`) — Techfest IIT Bombay AgentX Challenge 1

A zero-dependency, Python 3.9+ standard-library streaming shopping agent that recovers five structured product filters (`category`, `colour`, `size`, `brand`, `max_price`) one word at a time across plain English, Hindi-English code-mixed requests, mid-sentence corrections, late constraints, negations, hyphenated sizes, and typos, while keeping early commitment gated so wrong commits stay **0** (`0.01–0.02 ms/word` CPU latency).

## Results Summary (`v1.0.1`, `ENABLE_EARLY_COMMIT = False`)

| Version | Dataset | Score | Accuracy | Wrong Commits | Earliness | Searches/Req | Mean / p95 Latency |
|---|---|---:|---:|---:|---:|---:|---|
| Baseline (`BaselineAgent`) | `dev.jsonl` (300) | 20.0 | 0.527 | 0 | 0.0% | 1.53 | 0.00 / 0.00 ms/word |
| `v1.0-safe` | `dev.jsonl` (300) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.05 / 0.03 ms/word |
| `v1.0-safe` | `data/synth.jsonl` (1,800) | 39.8 | 0.994 | 0 | 0.0% | 1.00 | 0.07 / 0.79 ms/word |
| `v1.0-safe` | `data/unseen.jsonl` (220) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.06 / 0.03 ms/word |
| `v1.0-safe` (held-out) | `data/holdout.jsonl` (100) | 37.2 | 0.940 | 0 | 0.0% | 1.19 | 0.14 / 1.16 ms/word |
| **`v1.0.1` (final)** | `dev.jsonl` (300) | **40.0** | **1.000** | **0** | 0.0% | **1.00** | **0.01 / 0.02 ms/word** |
| **`v1.0.1` (final)** | `validate` (`dev_odd`, 150) | **40.0** | **1.000** | **0** | 0.0% | **1.00** | **0.01 / 0.02 ms/word** |
| **`v1.0.1` (final)** | `data/unseen.jsonl` (220) | **40.0** | **1.000** | **0** | 0.0% | **1.00** | **0.02 / 0.03 ms/word** |
| **`v1.0.1` (final)** | `data/synth.jsonl` (1,800) | **40.0** | **1.000** | **0** | 0.0% | **1.00** | **0.01 / 0.02 ms/word** |
| **`v1.0.1` (final)** | `data/holdout.jsonl` (100) | **39.8** | **1.000** | **0** | 0.0% | **1.11** | **0.01 / 0.02 ms/word** |

> **Early-Commit Acceptance Note:** In Phase 5 (`tools/bootstrap_ci.py`), the best early-commit candidate (`QUIET_DELAY=1, MIN_SLOTS_FILLED=2, MAX_SEARCHES=3, BLOCK_MARKER_PREFIX=True`) gained `+3.01` over `v1.0.1` OFF on pooled `validate + unseen + holdout` (`95% CI [+2.05, +3.90]`, wrong rate `0.64%`), **but** raised searches/request by `+0.281` (`1.304` vs `OFF 1.023 + 0.25` budget ceiling). Per the single-shot acceptance rule, `ENABLE_EARLY_COMMIT` stays `False` and the Phase 1 + Phase 4 improvements ship (`+2.56` on `holdout`, `95% CI [+0.86, +4.56]`).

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
