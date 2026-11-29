# 3-Minute Demo Video Script — Anticipatory Commerce (`v1.0-safe`)

**0:00–0:30 | Problem & Architecture**
- Open on the title slide / live demo UI (`http://127.0.0.1:8080`).
- Explain Challenge 1: requests arrive one word at a time; waiting until the end misses anticipation, while guessing early risks a `-1.0` wrong-commit penalty on corrections.
- Briefly highlight our two-layer architecture: streaming language tracker (`parsing.py`, Python stdlib, `0.05–0.06 ms/word`) separated from the 7-gate `commit_policy.py` and offline `priors.json`.

**0:30–1:05 | Demo 1: Plain Request (Gate Preview vs Safe Baseline)**
- Click **Preset: Plain** (`I need blue Pacevo running shoes size 9 under four thousand for daily runs if you have it`) with **Preview Gate ON**.
- Show slot chips filling live, candidate counter shrinking from `1074` toward `1`, and the green **`COMMITTED P0055 at word 16 of 18`** banner with trace (`searches=1`) while the `BaselineAgent` panel notes it waited all 18 words.

**1:05–1:40 | Demo 2: Mid-Request Correction**
- Click **Preset: Correction** (`show me black Loomsy tee, no wait, white size L below 1.2k for daily wear`).
- Point out the animated `black -> white` replacement chip when `no wait` arrives, returning `P0295` in `1` search while `BaselineAgent` fails (`P0506`).

**1:40–2:10 | Demo 3: Late Constraint & Hindi-English Code-Mixing**
- Click **Preset: Late Constraint** (`looking for Tanaro kurta under 1.5k for a wedding, oh and in maroon size M`), showing late slot completion to `P0555`.
- Click **Preset: Hindi-English** (`mujhe Strydo kaala joggers L size saadhe teen hazaar tak chahiye`), showing `kaala -> black`, `joggers -> track pants`, and `saadhe teen hazaar tak -> max_price 3500` resolving `P0819` in `1` search (while `BaselineAgent` returns `P0940`).

**2:10–3:00 | Benchmark Results & Safety Lesson**
- Show `RESULTS.md` / terminal output:
  - Baseline: Accuracy `0.527`, Score `20.0`, `1.53` searches/req.
  - `v1.0-safe` (`dev.jsonl`, 300): Accuracy `1.000` (`300/300` exact filters), Score `40.0`, `0` wrong commits, `1.00` search/req, `0.05 ms/word` (`p95 0.03 ms`).
  - Unseen-wording (`data/unseen.jsonl`, 220): Accuracy `1.000` (up from `0.900`), Score `40.0`, `0` wrong commits.
  - Stress test (`data/synth.jsonl`, 1,800 requests): Accuracy `0.994`, Score `39.8`, `0` wrong commits.
- Close on our key engineering takeaway: separating prediction from risk-gated commitment and validating against delayed synthetic corrections & unseen wording prevented overfitting to `dev.jsonl` and locked zero wrong commits.
