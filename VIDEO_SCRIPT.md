# 3-Minute Demo Video Script — Anticipatory Commerce Portal

## Launch & Pre-Flight Checklist
- **Launch command:** `cd ps1-anticipatory-commerce` -> `python demo/server.py --port 8080`
- **URL:** `http://127.0.0.1:8080/#live` (`1280x800` or `1440x900`, `100%` zoom)
- **Pre-record check:** Confirm `#healthBadge` shows `Gate=SAFE OFF · Quiet=5 · Priors=true`, optionally click **`Presentation`** (`P` key) for larger screen-recording typography (hides timeline & health badge), click **`Preset: Plain`** once (or use **`Auto tour`** to step all 4 presets with a `1.2s` pause), check mic, start `3:00` timer (`180s`).

---

## Timed Shot List (`3:00` / `180s` Total)

**0:00–0:20 (20s) | Hook: Live Streaming Recovery (`#live`)**
- Start on `#live` with **`Preset: Plain`** (`I would like dark blue Kudova trainers uk 9 below two thousand`).
- Highlight `dark blue -> navy`, `trainers -> running shoes`, `finish()` closing `"two thousand"` -> `max_price = 2000`, narrowing `1074 -> 2 -> 1` candidates to **`P0052`** (`Kudova Flux 4 Running Shoes, Navy`) while starter `BaselineAgent` misses the colour (`P0048`, `Blue`).

**0:20–1:05 (45s) | Live Agent: Corrections, Late Constraints & Hindi-English (`#live`)**
- *(20s)* **`Preset: Correction`**: highlight amber word/chip pulse (`grey -> white`), the candidate funnel sparkline drop (`1074 -> 1`), and side-by-side card win (`P0296` Loomsy Pocket T-Shirt, White in `1` search with **Copy ID** button vs Baseline `P0929` Cap in `2` searches).
- *(15s)* **`Preset: Late Constraint`**: show late `maroon` + `medium -> M` narrowing `21 -> 6 -> 1` to **`P0555`** (vs Baseline `P0553`).
- *(10s)* **`Preset: Hindi-English`**: show `kaala -> black`, `joggers -> track pants`, `saadhe teen hazaar ke andar -> 3500` resolving **`P0819`** Track Pants (vs Baseline `P0940` Cap).

**1:05–1:30 (25s) | Interactive Catalogue (`#catalogue`)**
- Switch to **Catalogue** (`#catalogue`), use the sticky filter bar (category/colour/max price + removable active filter chips), open a SKU card, and click **Try as request** to jump back to `#live` and replay a realistic streaming query.

**1:30–1:55 (25s) | Robustness View (`#robustness`)**
- Open **Robustness** (`#robustness`) on **`holdout (used to guide fixes, n=100)`**: show **100.0%** on `plain`, `code_mixed`, `late_constraint`, `correction`, `negation`, and `80.0%` on `typo` (tightened to `dl_min_ratio=0.83, len>=5` for `0` catalogue false positives).

**1:55–2:25 (30s) | Benchmarks View (`#benchmarks`)**
- Switch to **Benchmarks** (`#benchmarks`): compare starter `BaselineAgent` (`dev` `20.0`, `52.7%`, `1.53s`) against SAFE OFF (sortable columns, hover score tooltips):
  - `dev` (`300`, used in dev): **`40.0`**, **`100.0%`**, `0` wrong, `1.00` search/req (`validate` odd `dev`: `40.0`, `100.0%`).
  - `unseen` (`220`, used in dev): **`40.0`**, **`100.0%`**, `0` wrong, `1.00` search/req.
  - `holdout` (`100`, used to guide parser fixes, not independent): **`39.0`**, **`98.0%`**, `0` wrong, `1.11` searches/req (`+1.76` vs `v1.0-safe`).

**2:25–3:00 (35s) | How It Works, Cost & Acceptance Discipline (`#how` -> `#cost`)**
- Show **How it works** (`#how`, interactive 6-stage SVG pipeline) and **Cost & scale** (`#cost`): **`0.01 ms/word`** (`p95 0.02 ms` on `dev`), `0 LLM / 0 GPU`, stdlib Python 3.9+, `1,074` SKUs, `2,542` offline priors.
- Close on our quantitative gate check: our best early-commit candidate gained `+3.01` on pooled validation+held-out (`95% CI [+2.05, +3.89]`, `0.64%` wrong, `1.306` searches/req), gated strictly by the R3 independent locked check.
