# Anticipatory Commerce (`v1.0-safe`) — Techfest IIT Bombay AgentX Challenge 1

A zero-dependency, Python 3.9+ standard-library streaming shopping agent that recovers five structured product filters (`category`, `colour`, `size`, `brand`, `max_price`) one word at a time across plain English, Hindi-English code-mixed requests, mid-sentence corrections, late constraints, negations, and unseen phrasing, while strictly separating intent prediction from risk-gated commitment so wrong commits stay **0** (`0.05 ms/word` CPU latency).

## Results Summary

| Version | Dataset | Score | Accuracy | Wrong Commits | Earliness | Searches/Req | Mean / p95 Latency |
|---|---|---:|---:|---:|---:|---:|---|
| Baseline (`BaselineAgent`) | `dev.jsonl` (300) | 20.0 | 0.527 | 0 | 0.0% | 1.53 | 0.00 / 0.00 ms/word |
| `v0.1-safe` | `dev.jsonl` (300) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.08 / 0.06 ms/word |
| `v0.2-safe` | `dev.jsonl` (300) | 40.0 | 1.000 | 0 | 0.0% | 1.00 | 0.05 / 0.03 ms/word |
| `v0.2-safe` | `synth.jsonl` (1,800) | 39.8 | 0.994 | 0 | 0.0% | 1.00 | 0.08 / 0.81 ms/word |
| `v0.2-safe` (`unseen-before`) | `unseen.jsonl` (220) | 35.5 | 0.900 | 0 | 0.0% | 1.25 | 0.10 / 0.84 ms/word |
| **`v1.0-safe` (final)** | `dev.jsonl` (300) | **40.0** | **1.000** | **0** | 0.0% | **1.00** | **0.05 / 0.03 ms/word** |
| **`v1.0-safe` (final)** | `synth.jsonl` (1,800) | **39.8** | **0.994** | **0** | 0.0% | **1.00** | **0.07 / 0.79 ms/word** |
| **`v1.0-safe` (final)** | `unseen.jsonl` (220) | **40.0** | **1.000** | **0** | 0.0% | **1.00** | **0.07 / 0.05 ms/word** |
| **`v1.0-safe` (held-out)** | `holdout.jsonl` (100) | **37.2** | **0.940** | **0** | 0.0% | **1.19** | **0.42 / 2.75 ms/word** |

> **Generalisation Note:** `dev.jsonl`, `data/synth.jsonl`, and `data/unseen.jsonl` were all used during iterative parser generalisation and parameter sweeps. `data/holdout.jsonl` (100 requests) was created after freezing all code and evaluated with zero tuning (`0.940` accuracy, `37.2` score, `0` wrong commits).

## Architecture

```text
  word_t ──▶ [ Agent.observe(word_t) ] ──▶ [ Tracker.update(word_t) ]
                     │                           ├─ Normalize (₹, /-, 1.5k, twenty-five)
                     │                           ├─ Longest-match slots & cues (lexicon.py)
                     │                           ├─ Incremental English/Hindi numbers
                     │                           └─ Corrections, negations, guarded fuzzy
                     ▼
             [ commit_policy.decide ]
               ├─ 7 safety gates: closed number, quiet delay, complete cues,
               │  no trailing hedge, counted search == 1, slot match, budget
               ├─ Optional priors check (priors.json, USE_PRIORS)
               └─ Optional risk veto (risk_model.json, USE_RISK_MODEL=False)
                     │
                     ▼  (at finish())
             [ Agent._cached_search ] ──▶ self.tools.search(query, filters, k=3)
                                            └─ Least-confident-first -> category fallback
```

## Repository Structure
- **Runtime Agent & Language:** [agent.py](agent.py), [commit_policy.py](commit_policy.py), [parsing.py](parsing.py), [lexicon.py](lexicon.py), [priors.json](priors.json), [risk_model.json](risk_model.json)
- **Offline Builders & Training:** [build_lexicon.py](build_lexicon.py), [build_priors.py](build_priors.py), [synth.py](synth.py), [train_risk.py](train_risk.py)
- **Starter Kit (Unmodified):** [evaluate.py](evaluate.py), [search.py](search.py), [catalogue.csv](catalogue.csv), [dev.jsonl](dev.jsonl), [docs/STARTER_README.md](docs/STARTER_README.md)
- **Evaluation & Analysis Tools:** [tools/profile_data.py](tools/profile_data.py), [tools/check_filters.py](tools/check_filters.py), [tools/stress.py](tools/stress.py), [tools/build_unseen.py](tools/build_unseen.py), [tools/eval_unseen.py](tools/eval_unseen.py), [tools/sweep.py](tools/sweep.py), [tools/budget_sweep.py](tools/budget_sweep.py), [tools/loss_report.py](tools/loss_report.py)
- **Tests & Demo:** [tests/cases.jsonl](tests/cases.jsonl), [tests/run_cases.py](tests/run_cases.py), [tests/test_robustness.py](tests/test_robustness.py), [demo/server.py](demo/server.py), [demo/index.html](demo/index.html)
- **Docs & Logs:** [ABSTRACT.md](ABSTRACT.md), [NOTES.md](NOTES.md), [RESULTS.md](RESULTS.md), [TRAINING.md](TRAINING.md), [QA_PREP.md](QA_PREP.md), [DECISIONS.md](DECISIONS.md), [PROGRESS.md](PROGRESS.md), [CHANGELOG.md](CHANGELOG.md), [VIDEO_SCRIPT.md](VIDEO_SCRIPT.md), [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md), [improvements_roadmap.py](improvements_roadmap.py)

## Quick Start
```bash
cd ps1-anticipatory-commerce
python tasks.py all    # or `make all`: runs train + test + eval + stress + unseen
python tasks.py demo   # or `make demo`: starts http://127.0.0.1:8080 interactive UI
```

## Rules Compliance
- **Python 3.9+ standard library only:** Zero third-party runtime dependencies or external CDNs. Verified at runtime on **Python 3.12.10**; actual Python 3.9 runtime execution is **UNVERIFIED** on this machine (checked statically via `ast`).
- **Counted lookups:** Every runtime product lookup flows through `self.tools.search(...)`; `priors.json` stores integer subset counts only and can be disabled via `commit_policy.CONFIG["USE_PRIORS"] = False`.
- **Zero runtime test-data reads:** `dev.jsonl`, `data/synth.jsonl`, and `data/unseen.jsonl` are never opened at runtime.
- **Unmodified starter files:** `evaluate.py`, `search.py`, `catalogue.csv`, and `dev.jsonl` remain untouched.

## Limitations
- Early commitment is intentionally disabled (`ENABLE_EARLY_COMMIT = False`, `v1.0-safe`) because delayed corrections after 3–4 word fillers trigger `-1.0` wrong-commit penalties (`results/sweep.csv`, `TRAINING.md`).
- Devanagari script input does not crash (`test_robustness.py`) but relies on query fallback rather than structured slot extraction; short-word synthetic typos remain at `0.928` under conservative fuzzy thresholds (`0.84`).

## Credits
- Starter kit (`evaluate.py`, `search.py`, `catalogue.csv`, `dev.jsonl`) by Techfest IIT Bombay & Rezolve AI (`docs/STARTER_README.md`).
- Agent, streaming parser, training pipeline, benchmarks, and web demo built by the team in pure Python 3.9 standard library.
