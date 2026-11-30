# Portal Facts for Demo Script (`v1.0.1`)

All outputs below were captured verbatim from live `demo/server.py` `simulate_request` calls (`ENABLE_EARLY_COMMIT=False`, `catalogue_size=1074`).

## 1. `Preset: Plain` (`data-preset="plain"`)
- **Text:** `"I would like dark blue Kudova trainers uk 9 below two thousand"` (`12` words)
- **Our Agent:** `P0052` — `Kudova Flux 4 Running Shoes, Navy` (`searches=1`, `final_slots`: `category="running shoes"`, `colour="navy"`, `size="9"`, `brand="Kudova"`, `max_price=2000`)
- **Starter Baseline (`BaselineAgent`):** `P0048` — `Kudova Flux 4 Running Shoes, Blue` (`searches=1`)
- **Slots that changed:** `w5(blue) colour:None->navy`, `w6(Kudova) brand:None->Kudova`, `w7(trainers) category:None->running shoes`, `w9(9) size:None->9`, `finish() max_price:None->2000`
- **Candidate trail:** `1:1074 -> 2:1074 -> 3:1074 -> 4:1074 -> 5:189 -> 6:21 -> 7:8 -> 8:8 -> 9:2 -> 10:2 -> 11:2 -> 12:2 -> finish():1`

## 2. `Preset: Correction` (`data-preset="correction"`)
- **Text:** `"show me charcoal Loomsy tee, actually switch to white extra large below 1.2k"` (`13` words)
- **Our Agent:** `P0296` — `Loomsy Pocket T-Shirt, White` (`searches=1`, `final_slots`: `category="t-shirts"`, `colour="white"`, `size="XL"`, `brand="Loomsy"`, `max_price=1200`)
- **Starter Baseline (`BaselineAgent`):** `P0929` — `Loomsy Washed Cotton Cap, White` (`searches=2`)
- **Slots that changed:** `w3(charcoal) colour:None->grey`, `w4(Loomsy) brand:None->Loomsy`, `w5(tee,) category:None->t-shirts`, `w9(white) colour:grey->white` (correction), `w11(large) size:None->XL`, `w13(1.2k) max_price:None->1200`
- **Candidate trail:** `1:1074 -> 2:1074 -> 3:119 -> 4:12 -> 5:3 -> 6:3 -> 7:3 -> 8:3 -> 9:3 -> 10:3 -> 11:1 -> 12:1 -> 13:1 -> finish():1`

## 3. `Preset: Late Constraint` (`data-preset="late"`)
- **Text:** `"looking for Tanaro kurta within 1.5k for a celebration, oh also maroon size medium"` (`14` words)
- **Our Agent:** `P0555` — `Tanaro A-Line Kurta, Maroon` (`searches=1`, `final_slots`: `category="kurtas"`, `colour="maroon"`, `size="M"`, `brand="Tanaro"`, `max_price=1500`)
- **Starter Baseline (`BaselineAgent`):** `P0553` — `Tanaro A-Line Kurta, Maroon` (`searches=2`)
- **Slots that changed:** `w3(Tanaro) brand:None->Tanaro`, `w4(kurta) category:None->kurtas`, `w6(1.5k) max_price:None->1500`, `w12(maroon) colour:None->maroon`, `w14(medium) size:None->M`
- **Candidate trail:** `1:1074 -> 2:1074 -> 3:92 -> 4:21 -> 5:21 -> 6:21 -> 7:21 -> 8:21 -> 9:21 -> 10:21 -> 11:21 -> 12:6 -> 13:6 -> 14:1 -> finish():1`

## 4. `Preset: Hindi-English` (`data-preset="hindi"`)
- **Text:** `"mujhe Strydo kaala joggers large size saadhe teen hazaar ke andar dikhao"` (`12` words)
- **Our Agent:** `P0819` — `Strydo Lightweight Track Pants, Black` (`searches=1`, `final_slots`: `category="track pants"`, `colour="black"`, `size="L"`, `brand="Strydo"`, `max_price=3500`)
- **Starter Baseline (`BaselineAgent`):** `P0940` — `Strydo Running Cap, Black` (`searches=1`)
- **Slots that changed:** `w2(Strydo) brand:None->Strydo`, `w3(kaala) colour:None->black`, `w4(joggers) category:None->track pants`, `w5(large) size:None->L`, `w11(andar) max_price:None->3500`
- **Candidate trail:** `1:1074 -> 2:106 -> 3:16 -> 4:9 -> 5:2 -> 6:2 -> 7:2 -> 8:2 -> 9:2 -> 10:2 -> 11:2 -> 12:2 -> finish():2`

## 5. Benchmark Snapshot (`results/early/final_eval.csv`, SAFE OFF after `R1a` Tightening)
- `dev` (`300`, used during dev): `40.0` (`100.0%` acc, `0` wrong, `1.00` search/req, `0.01 ms/word`)
- `validate` (`dev_odd`, `150`, used during dev): `40.0` (`100.0%` acc, `0` wrong, `1.00` search/req, `0.01 ms/word`)
- `unseen` (`220`, used during dev): `40.0` (`100.0%` acc, `0` wrong, `1.00` search/req, `0.01 ms/word`)
- `holdout` (`100`, used to guide parser fixes, not independent): `39.0` (`98.0%` acc, `+1.76` vs `v1.0-safe` `37.2`, `0` wrong, `1.11` searches/req, `0.01 ms/word`)
- `synth` (`1,800`, used during dev): `40.0` (`100.0%` acc, `0` wrong, `1.00` search/req, `0.02 ms/word`)
