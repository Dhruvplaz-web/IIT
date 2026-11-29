# Architecture Note — Anticipatory Commerce (`v0.2-safe`)

## 1. Streaming Pipeline
Requests arrive one token at a time into `Agent.observe(word)` (`agent.py`):
1. **Language Layer (`lexicon.py`, `parsing.py`):** Offline `build_lexicon.py` extracts canonical `category`, `colour`, `brand`, and `size` vocabularies (singular/plural) from `catalogue.csv` and merges general retail synonyms, multiword colours, English/Hindi number words, unit/price cues, and correction/late-constraint markers. `Tracker.update(word)` normalizes punctuation/currency (`₹1500`, `1,500`, `1.5k`, `2XL`), runs longest-match phrase extraction (so `navy blue` overrides `blue`, `no more than` revokes `no`), parses incremental numbers (`number_open=True` until closed), replaces corrected slots on markers (`no wait`, `oops`, `nahi`, `matlab`), and applies guarded fuzzy matching (`len >= 5`, ratio `>= 0.84`, never on size/unit cues).
2. **Offline Priors (`build_priors.py` -> `priors.json`):** Stores integer row counts for all 2,542 non-empty `(category, colour, size, brand)` subsets in `catalogue.csv`. Controlled by `commit_policy.CONFIG["USE_PRIORS"]` (default `True`; toggleable in one line). At runtime, priors only gate whether spending a `tools.search()` call is worthwhile (requiring `prior_count == 1` without a price constraint, or `1..8` with `max_price`); product IDs always come strictly from counted `self.tools.search(...)` calls.
3. **Decision Layer (`commit_policy.py` -> `decide`):** Separates *intent prediction* from *commitment*. Early commit requires all 7 gates: `(a)` `number_open` False, `(b)` `recent_correction` False and `words_since_change >= QUIET_DELAY`, `(c)` `cue_pending` False, `(d)` cached counted search returned `len(hits) == 1`, `(e)` hit matches all active slots, `(f)` `searches_used < MAX_SEARCHES`, and `(g)` `trailing_hedge` False. `finish()` finalizes any trailing number and re-verifies with `frozenset` search caching and least-confident-first fallback relaxation.

## 2. The Quiet-Delay Lesson & Safety Selection
Under the competition scoring (`-1.0` per wrong commit vs `+0.6 * earliness`), a single premature commit erases roughly ten early wins. While `QUIET_DELAY=3` scored `40.6` (`0` wrong commits) on `dev.jsonl` and `QUIET_DELAY=2` reached `42.52` on odd dev, our 1,800-request synthetic stress suite (`data/synth.jsonl`, including delayed corrections 1–3 words after uniqueness and after `"UK"`/price phrases) exposed `21` wrong commits at `QUIET_DELAY=3` and `4` wrong commits even at `QUIET_DELAY=5`. Applying our Phase 3 zero-wrong-commit rule mechanically across all 72 swept configs (`results/sweep.csv`) disabled early commits (`ENABLE_EARLY_COMMIT = False`, `v0.2-safe`), guaranteeing `0` wrong commits and `40.0` score (`1.000` accuracy, `1.00` search/req).

## 3. Runtime Rule Compliance & Latency
- Python 3.9+ standard library only (`0.05–0.08 ms/word` mean latency on `dev.jsonl`, `p95 0.03–0.06 ms` when gate is off; `0.11 ms/word` with gate active).
- Zero runtime reads of `dev.jsonl` or `data/synth.jsonl`; all product lookups flow through `self.tools.search`.

## 4. Credits and Third-Party Code
- Starter kit (`evaluate.py`, `search.py`, `catalogue.csv`, `dev.jsonl`) provided by Techfest IIT Bombay / Rezolve AI.
- All agent, lexicon, parser, stress-test, sweep, and demo modules are original Python 3.9 standard-library implementations with zero third-party packages or external CDNs.
