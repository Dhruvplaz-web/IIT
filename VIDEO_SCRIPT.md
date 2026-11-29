# 3-Minute Demo Video Script — Anticipatory Commerce (`v1.0-safe`)

## Launch & Pre-Flight Checklist
- **Launch command:**
  ```bash
  cd ps1-anticipatory-commerce
  python demo/server.py --port 8080
  ```
- **Browser target:** Open `http://127.0.0.1:8080` at `1440x900` (`100%` zoom).
- **Checks before hitting Record:**
  - Server responds `200 OK` and preset buttons reset cleanly.
  - Terminal tab or `RESULTS.md` is open in another window/tab for the closing segment.
  - Mic level checked; screen timer visible to finish within **`2:55` (`175s <= 3:00`)**.

---

## Timed Shot List (`2:55` Total)

**0:00–0:25 (25s) | Problem & Architecture**
- Show live demo UI (`http://127.0.0.1:8080`).
- Say: *"Techfest AgentX Challenge 1 streams shopping requests one word at a time. Guessing too early risks a `-1.0` wrong-commit penalty when users change their mind; waiting until the end loses anticipation. Our stdlib-only Python solution separates `parsing.Tracker` (`0.05–0.08 ms/word` on `dev`) from a 7-gate `commit_policy` backed by offline `priors.json`."*

**0:25–1:00 (35s) | Demo 1: Plain Request (`Preset: Plain`, `Preview Gate ON`)**
- Select **`Preview Gate ON (QUIET_DELAY=3)`** and click **`Preset: Plain`** (`I need blue Pacevo running shoes size 9 under four thousand for daily runs if you have it`).
- Show slot chips filling word by word, candidate count narrowing from `1074` to `1`, and the green **`COMMITTED P0055 at word 16 of 18`** banner (`searches=1`) vs `BaselineAgent` waiting all 18 words.

**1:00–1:35 (35s) | Demo 2: Mid-Request Correction (`Preset: Correction`)**
- Click **`Preset: Correction`** (`show me black Loomsy tee, no wait, white size L below 1.2k for daily wear`).
- Point out `black -> white` slot replacement when `no wait` arrives, resolving **`P0295`** in `1` search while `BaselineAgent` commits the wrong item (`P0506`).

**1:35–2:10 (35s) | Demo 3: Late Constraint & Hindi-English Code-Mixing**
- Click **`Preset: Late Constraint`** (`looking for Tanaro kurta under 1.5k for a wedding, oh and in maroon size M`), showing late slot completion to **`P0555`**.
- Click **`Preset: Hindi-English`** (`mujhe Strydo kaala joggers L size saadhe teen hazaar tak chahiye`), showing `kaala -> black`, `joggers -> track pants`, `saadhe teen hazaar tak -> max_price 3500` resolving **`P0819`** in `1` search (vs `BaselineAgent` returning `P0940`).

**2:10–2:55 (45s) | Benchmarks, Held-Out Check & Safety Lesson**
- Switch briefly to `RESULTS.md` / terminal output and summarize:
  - Baseline (`BaselineAgent`): Accuracy `0.527`, Score `20.0`, `1.53` searches/req.
  - `v1.0-safe` (`dev.jsonl`, 300): Accuracy `1.000` (`300/300` filters), Score `40.0`, `0` wrong commits, `1.00` search/req.
  - `data/unseen.jsonl` (220): Accuracy `1.000`, Score `40.0`, `0` wrong commits; `data/synth.jsonl` (1,800): Accuracy `0.994`, Score `39.8`, `0` wrong commits.
  - Untuned `data/holdout.jsonl` (100, generated after freeze): Accuracy `0.940`, Score `37.2`, `0` wrong commits — honestly isolating remaining typo/hyphenation edge cases.
- Close: *"Separating slot prediction from risk-gated commitment kept wrong commits at `0` across all four test suites."*
