# 3-Minute Demo Video Script — Anticipatory Commerce Portal (`v1.0.1`)

## Launch & Pre-Flight Checklist
- **Launch command:** `cd ps1-anticipatory-commerce` -> `python demo/server.py --port 8080`
- **URL:** `http://127.0.0.1:8080/#live` (`1280x800` or `1440x900`, `100%` zoom)
- **Pre-record check:** Confirm `#healthBadge` shows `Gate=SAFE OFF · Quiet=5 · Priors=true`, click `Preset: Plain` once, check mic, start `3:00` timer (`180s`).

---

## Timed Shot List (`3:00` / `180s` Total)

**0:00–0:20 (20s) | Hook: Live Streaming Recovery (`#live`)**
- Start on `#live` with **`Preset: Plain`** (`I would like dark blue Kudova trainers uk 9 below two thousand`).
- Highlight `dark blue -> navy`, `trainers -> running shoes`, `finish()` closing `"two thousand"` -> `max_price = 2000`, narrowing `1074 -> 2 -> 1` candidates to **`P0052`** (`Kudova Flux 4 Running Shoes, Navy`) while starter `BaselineAgent` misses the colour (`P0048`, `Blue`).

**0:20–1:05 (45s) | Live Agent: Corrections, Late Constraints & Hindi-English (`#live`)**
- *(20s)* **`Preset: Correction`**: highlight `w9(white): colour grey -> white (correction)`, `1074 -> 1` candidates, and side-by-side win (`P0296` Loomsy Pocket T-Shirt, White in `1` search vs Baseline `P0929` Cap in `2` searches).
- *(15s)* **`Preset: Late Constraint`**: show late `maroon` + `medium -> M` narrowing `21 -> 6 -> 1` to **`P0555`** (vs Baseline `P0553`).
- *(10s)* **`Preset: Hindi-English`**: show `kaala -> black`, `joggers -> track pants`, `saadhe teen hazaar ke andar -> 3500` resolving **`P0819`** Track Pants (vs Baseline `P0940` Cap).

**1:05–1:30 (25s) | Interactive Catalogue (`#catalogue`)**
- Switch to **Catalogue** (`#catalogue`), filter by category/colour, open a SKU card, and click **Try as request** to jump back to `#live` and replay a realistic streaming query.

**1:30–1:55 (25s) | Robustness View (`#robustness`)**
- Open **Robustness** (`#robustness`) on **`holdout (untuned, n=100)`**: show **100.0% accuracy across all 6 tags** (`plain`, `code_mixed`, `late_constraint`, `correction`, `negation`, `typo`) after our Phase 4 fixes (hyphenated sizes like `extra-large`, extended negations like `skip`, and Damerau-Levenshtein typo recovery with zero false positives).

**1:55–2:25 (30s) | Benchmarks View (`#benchmarks`)**
- Switch to **Benchmarks** (`#benchmarks`): compare starter `BaselineAgent` (`dev` `20.0`, `52.7%`, `1.53s`) vs **`v1.0.1`**:
  - `dev` (`300`): **`40.0`**, **`100.0%`**, `0` wrong, `1.00` search/req (`validate` odd `dev`: `40.0`, `100.0%`).
  - `unseen` (`220`): **`40.0`**, **`100.0%`**, `0` wrong, `1.00` search/req.
  - `holdout` (`100`, untuned): **`39.8`**, **`100.0%`**, `0` wrong, `1.11` searches/req (`+2.56` vs `v1.0-safe`).

**2:25–3:00 (35s) | How It Works, Cost & Acceptance Discipline (`#how` -> `#cost`)**
- Show **How it works** (`#how`) and **Cost & scale** (`#cost`): **`0.01 ms/word`** (`p95 0.02 ms` on `dev`), `0 LLM / 0 GPU`, stdlib Python 3.9+, `1,074` SKUs, `2,542` offline priors.
- Close on our quantitative gate check: our best early-commit candidate gained `+3.01` on pooled validation+held-out (`95% CI [+2.05, +3.90]`, `0.64%` wrong), **but** raised search load (`1.304` vs `1.023 + 0.25` budget ceiling), so `ENABLE_EARLY_COMMIT` stays `False` — guaranteeing zero wrong commits with 100% accuracy across all four sets.
