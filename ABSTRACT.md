# Anticipatory Commerce: Separating Intent Prediction from Risk-Gated Commitment

## Build Summary & Innovation
Conversational shopping assistants normally wait for the full user utterance before querying the catalogue, missing anticipation opportunities while risking jarring mistakes on mid-sentence corrections (*"black, no wait, white"*). We built a zero-dependency, Python 3.9 standard-library streaming shopping agent that cleanly separates **incremental filter prediction** (`parsing.py` + `lexicon.py`) from **risk-gated commitment** (`commit_policy.py` + `agent.py`).

Offline (`build_lexicon.py`), we compile canonical vocabularies from `catalogue.csv` alongside retail synonyms (*slides -> sandals*, *runners -> running shoes*, *windcheater -> jackets*), multiword colours (*navy blue -> navy*), incremental English/Hindi number-word parsing (*forty five hundred*, *saadhe teen hazaar*, *pandrah sau*), negation blocking (*not black*, *anything but*), correction replacement, late-constraint handling, and guarded fuzzy typo recovery.

At the decision layer, we introduce two innovations:
1. **7-Gate Commitment Separation & Offline Prior Filtering:** `build_priors.py` precomputes subset match counts (`priors.json`) so the agent skips futile early searches when many SKUs still match, while `MAX_WASTED_SEARCHES_PER_REQUEST` bounds speculative calls. `commit_policy.decide()` gates early commitment on closed numbers, quiet delay since the last slot edit, complete unit/price cues, absence of trailing hedges, counted search uniqueness (`candidates == 1`), and strict slot consistency.
2. **Mechanical Zero-Wrong-Commit Validation & Unseen Stress Testing:** Because a wrong commit incurs a `-1.0` penalty (~10x the typical earliness gain), we validate beyond `dev.jsonl` (`300` requests) using a `1,800`-request synthetic stress suite (`synth.py`) with delayed corrections and a `220`-request unseen-wording suite (`data/unseen.jsonl`). Across a 72-configuration sweep (`tools/sweep.py`), early committing scored `42.5` on held-out odd dev (`0` wrong commits) yet suffered `4–31` wrong commits on synthetic delayed corrections. Our automated selector therefore locks the safe configuration (`v1.0-safe`, early commit disabled) rather than overfitting `dev`.

## Impact, Cost & Latency
On `dev.jsonl`, `v1.0-safe` raises end-to-end product accuracy from the `0.527` baseline to **`1.000`**, doubles the competition score from **`20.0` to `40.0`**, reduces searches per request from `1.53` to **`1.00`** (`0.00` wasted), and maintains **`0`** wrong commits across `dev.jsonl` (`300/300`, `40.0`), `data/unseen.jsonl` (`220/220`, improved from `0.900`/`35.5` to **`1.000`/`40.0`**), and `data/synth.jsonl` (`1,800` requests, accuracy `0.994`, score `39.8`).

Because the runtime uses deterministic longest-match lookups and `frozenset` query caching with zero LLM or external API calls, measured CPU latency on `dev.jsonl` is **`0.05 ms/word`** (`p95 0.03 ms/word`), giving zero external token or GPU cost per request.

## Path to a Real Store
In production retail search (Elasticsearch, Algolia, or PostgreSQL facet indexes), `Agent` attaches behind a WebSocket keystroke or ASR partial-transcript stream: `build_lexicon.py` and `build_priors.py` refresh nightly from the live SKU catalog, `tools.search` maps to indexed facet queries, and the gated commit policy can warm a UI product cache silently until user speech stabilizes.
