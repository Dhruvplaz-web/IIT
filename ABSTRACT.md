# Anticipatory Commerce: Separating Intent Prediction from Risk-Gated Commitment

## Build Summary & Innovation
Modern conversational shopping assistants wait for the full user utterance before querying the catalogue, missing opportunities to anticipate intent while also risking jarring errors if they act too early on mid-sentence corrections (*"black, no wait, white"*). We built a zero-dependency, Python 3.9 standard-library streaming shopping agent that cleanly separates **incremental filter prediction** (`parsing.py` + `lexicon.py`) from **risk-gated commitment** (`commit_policy.py` + `agent.py`).

At the language layer, an offline builder (`build_lexicon.py`) compiles canonical vocabularies from `catalogue.csv` alongside retail synonyms (*slides -> sandals*, *runners -> running shoes*), multiword colours (*navy blue -> navy*), incremental English/Hindi number-word parsing (*forty five hundred*, *saadhe teen hazaar*, *pandrah sau*), correction replacement, late-constraint handling, and guarded fuzzy typo recovery.

At the decision layer, we introduce two innovations:
1. **7-Gate Commitment Separation & Offline Prior Filtering:** `build_priors.py` precomputes subset match counts (`priors.json`) so the agent skips futile early searches when dozens of SKUs still match. `commit_policy.decide()` gates early commitment on closed numbers, quiet delay since the last slot edit, complete unit/price cues, absence of trailing hedges, counted search uniqueness (`candidates == 1`), and strict slot consistency.
2. **Mechanical Zero-Wrong-Commit Validation:** Because a wrong commit incurs a `-1.0` penalty (roughly ten times the typical earliness reward), we pair the `300`-request `dev.jsonl` benchmark with a `1,800`-request synthetic stress suite (`synth.py`) featuring delayed corrections 1–3 words after uniqueness. Across a 72-configuration sweep (`tools/sweep.py`), early committing scored `42.5` on held-out odd dev (`0` wrong commits) yet suffered `4–31` wrong commits on synthetic delayed corrections. Our automated selector therefore locks the safe fallback (`v0.2-safe`, early commit disabled) rather than overfitting dev.

## Impact, Cost & Latency
On `dev.jsonl`, `v0.2-safe` raises end-to-end product accuracy from the `0.527` baseline to **`1.000`**, doubles the competition score from **`20.0` to `40.0`**, reduces searches per request from `1.53` to **`1.00`** (zero wasted searches), and maintains **`0`** wrong commits across `100%` of `dev.jsonl` (`300/300`) and `data/synth.jsonl` (`1,800/1,800`, accuracy `0.994`).

Because the runtime uses deterministic longest-match lookups and `frozenset` query caching with zero LLM API calls, mean processing latency is **`0.05–0.08 ms/word`** (`p95 <= 0.81 ms`) on CPU, yielding negligible compute cost (< \$0.00001 per 1,000 requests on standard cloud VMs) and zero external token spend.

## Path to a Real Store
In production retail search (ElasticSearch, Algolia, or PostgreSQL/Redis facet stores), `Agent` plugs directly behind a WebSocket keystroke or ASR partial-transcript stream: `build_lexicon.py` and `build_priors.py` regenerate nightly from the live SKU catalog, `tools.search` maps to indexed facet queries, and the gated commit policy can safely prefetch product cards into a warm UI cache before revealing a final recommendation once user speech stabilizes.
