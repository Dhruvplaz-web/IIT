# 3-Minute Demo Video Script — Anticipatory Commerce Portal (`v1.0-safe`)

## Launch & Pre-Flight Checklist
- **Launch command:** `cd IIT` (or repo folder) -> `python demo/server.py --port 8080`
- **URL:** `http://127.0.0.1:8080/#live` (`1280x800` or `1440x900`, `100%` zoom)
- **Pre-record check:** Confirm `#healthBadge` shows `Gate=SAFE OFF · Quiet=5 · Priors=true`, click `Preset: Plain` once so the opening hook starts mid-stream cleanly, check mic, start `3:00` timer (`180s`).

---

## Timed Shot List (`3:00` / `180s` Total)

**0:00–0:20 (20s) | Hook: Live Streaming Recovery (`#live`)**
- Start on `#live` with **`Preset: Plain`** (`I would like dark blue Kudova trainers uk 9 below two thousand`) streaming.
- Show `dark blue -> navy`, `trainers -> running shoes`, `finish()` closing `"two thousand"` -> `max_price = 2000`, narrowing `1074 -> 2 -> 1` candidates to **`P0052`** (`Kudova Flux 4 Running Shoes, Navy`), while starter `BaselineAgent` picks the wrong colour **`P0048`** (`Blue`).

**0:20–1:05 (45s) | Live Agent: Corrections, Late Constraints & Hindi-English (`#live`)**
- *(20s)* Click **`Preset: Correction`** (`show me charcoal Loomsy tee, actually switch to white extra large below 1.2k`): show **Agent Activity Timeline** logging `w9(white): colour: grey -> white (correction)`, gate lights, `1074 -> 1` candidates, and side-by-side diff (`Our Agent` **`P0296`** Loomsy Pocket T-Shirt, White in `1` search vs `BaselineAgent` **`P0929`** Cap in `2` searches).
- *(15s)* Click **`Preset: Late Constraint`** (`looking for Tanaro kurta within 1.5k for a celebration, oh also maroon size medium`): highlight late `maroon` + `medium -> M` narrowing `21 -> 6 -> 1` to **`P0555`** (vs `BaselineAgent` **`P0553`**).
- *(10s)* Click **`Preset: Hindi-English`** (`mujhe Strydo kaala joggers large size saadhe teen hazaar ke andar dikhao`): show `kaala -> black`, `joggers -> track pants`, `saadhe teen hazaar ke andar -> 3500` resolving **`P0819`** Track Pants (vs `BaselineAgent` **`P0940`** Cap).

**1:05–1:45 (40s) | Robustness View (`#robustness`)**
- Click the **Robustness** tab (`#robustness`), defaulting to **`holdout (untuned, n=100)`**.
- Show `code_mixed` (`100.0%`), `late_constraint` (`100.0%`), `plain` (`100.0%`), `negation` (`93.8%`), `correction` (`90.9%`), and call out the weakest tag honestly: **`typo` at `60.0%` accuracy** (`n=10`, score `24.0`, missed short/transposition typos like `"blak"`/`"wihte"` and hyphenated `"extra-large"`).
- Toggle Dataset selector to `unseen (n=220)` and `dev (n=300)` showing `100.0%` across all tags (both `used during development`).

**1:45–2:15 (30s) | Benchmarks View (`#benchmarks`)**
- Click **Benchmarks** tab (`#benchmarks`).
- Compare starter `BaselineAgent` (`dev`: Score `20.0`, Acc `52.7%`, `1.53` searches/req) against `v1.0-safe`:
  - `dev` (`300`, tuned): Score **`40.0`**, Acc **`100.0%`**, **`0`** wrong commits, **`1.00`** search/req.
  - `unseen` (`220`, tuned): Score **`40.0`**, Acc **`100.0%`**, **`0`** wrong commits, **`1.00`** search/req.
  - `synth` (`1,800`, tuned): Score **`39.8`**, Acc **`99.4%`**, **`0`** wrong commits, **`1.00`** search/req.
  - `holdout` (`100`, untuned check): Score **`37.2`**, Acc **`94.0%`**, **`0`** wrong commits, **`1.19`** searches/req.

**2:15–2:45 (30s) | How It Works + Cost & Scale (`#how` -> `#cost`)**
- Click **How it works** (`#how`): walk quickly across the 6-box inline SVG pipeline (`Word Stream -> Tracker -> Slots + Conf -> Commit Gates [OFF] -> Search [cache + priors] -> finish()`).
- Click **Cost & scale** (`#cost`): point out measured cards (`0.05 ms/word` mean, `p95 0.03 ms` on `dev`, `1.00` search/req on `dev`/`unseen`/`synth`, `0 LLM / 0 GPU`, stdlib Python 3.9+, `1,074` SKUs, `2,542` offline priors).

**2:45–3:00 (15s) | Safety-First Choice & Next Steps**
- Explain why `ENABLE_EARLY_COMMIT=False` stayed locked: a `-1.0` wrong commit erases ~10 early wins, and our 72-config sweep exposed `4–21` wrong commits on synthetic delayed corrections. Locking `0` wrong commits wins cleanly today; next step (`improvements_roadmap.py`) is pairing request-length priors with calibrated risk scores to unlock safe early commits and closing the remaining `holdout` typo/hyphenation gaps.
