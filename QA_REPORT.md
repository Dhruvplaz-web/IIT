# Independent QA & Red-Team Audit Report (`ps1-anticipatory-commerce`)

- **Audit Date (IST):** 2026-11-29 (`23:22`–`23:44`)
- **Targets Audited:**
  - **T1 (`origin/main` fresh clone):** `e6a7fb51c087aa056fee20cd6e5695bf2b123051`
  - **T2 (`feat/portal-catalogue` working branch):** `2da82f653ac266b505959f442d895973cd7ea191` (audited from branch `qa/full-check`)
- **Runtime:** Windows host, `Python 3.12.10` (`py -0p` / `py --version`: no Python 3.9 installed locally).

---

## 1. Check Status Matrix (`1.1` – `4.3`)

| ID | Check | Status | Notes |
|---|---|---|---|
| `1.1` | Fresh-clone E2E (T1) | **PASS** | `run_cases` 10/10, `test_robustness` 6/6, `check_filters` 300/300, `stress` 39.8/0.994/0, `eval_unseen` 40.0/1.000/0, `dev` 40.0/1.000/0; `agentx_challenge1_demo.mp4` missing on disk |
| `1.2` | Judge-run simulation (T1) | **FAIL** (Starter script Windows bug) | Relative cross-cwd, shuffled (0 diffs), `--limit 50`, dup IDs, holdout (37.2/0.940/0), cp1252 Unicode, import hygiene (`131.2ms`) PASS; `C:\...` drive-letter `--agent` path crashes `evaluate.py:103` |
| `1.3` | Deterministic CI checks (T1 & T2) | **PASS** (with LOW findings) | `py_compile`, AST `3.9`, stdlib-only imports, core network, secrets, `<=5MB`, starter `v1.0-safe` diff, `results/*.jsonl` 16-key schema all clean; 3 local Windows paths in `PUSH_LOG.md`/`DOC_ISSUES_B.md` |
| `1.4` | Model & Reproducibility (T2) | **PASS** | `risk_model.json` (9 weights), `priors.json` (`2,542/2,542` 0 diffs), `build_lexicon.py`/`build_priors.py`/`train_risk.py` byte-for-byte reproducible |
| `1.5` | Claims ledger & Doc links | **FAIL** | `ABSTRACT.md` 431 words (`<=500`); discrepancies found in `PROGRESS.md`, `T1 VIDEO_SCRIPT.md`, `submission_package/LINKS.txt`, dirty `QA_PREP.md`, and `agentx_challenge1_demo.mp4` missing |
| `1.6` | Git state & T1 vs T2 | **FAIL** (Deployment gap) | `origin/main` (T1) lacks the 6-tab portal on `feat/portal-catalogue` (T2: `5 files, +1727/-381`). Portal logs are NOT git-ignored |
| `2.1` | Unit/component (`qa/test_components.py`) | **PASS** | 2,000 seeded cases ran in `17.75s` with `0` failures |
| `2.2` | Tool-use contract | **PASS** | 300 requests, `observe_searches=0`, 1 `Tools.search` call/req, 0 bad args/returns, 0 direct data reads in `Agent` |
| `2.3` | Edge-case matrix (44 cases) | **PASS** (with HIGH/MED notes) | 0 uncaught crashes; `100k` unknown `"filler"` stream took `123,046ms`; `1e9` ignored; `price_corrected_last` stayed `5000` |
| `2.4` | Trajectories & rescore | **PASS** | `dev` 0 flips>3, 0 mono violations, `+0.47w` vs oracle; `holdout` 1 mono violation (`typo 0.600`); rescore `0.0` diff vs logs |
| `2.5` | Red-team text & ReDoS | **FAIL** (`OverflowError`) | `parsing.py:344` throws `OverflowError` on `>308`-digit numbers (`"1"*50000`, `"9"*400`), wiping slots in `finish()` |
| `3.1` | Demo flows E2E (T2) | **PASS** | All 6 routes, history back/fwd, unknown fallback, 0 missing/dup IDs, `P0296` agent parity, offline banner, reload reset |
| `3.2` | DOM & Accessibility (T2) | **PASS** (LOW findings) | All WCAG AA contrasts >= `4.51:1`, 0 missing AX names, 0 `390px`/`200%` overflow; missing `role="tab"`, `prefers-reduced-motion`, 15 touch targets `<44px` |
| `3.3` | Friction & Windows blockers | **FAIL** (`HIGH`) | Duplicate `demo/server.py` bind on same Windows port silently hangs instead of failing; `py` absent; docs say `cd IIT` |
| `3.4` | Server security (T2) | **FAIL** (`HIGH`) | Lone surrogate `\ud800` & `100k`-deep JSON drop socket via unhandled exception; 10 MB body uncapped; huge CL blocks handler |
| `4.1`–`4.3` | Agent & Server Load / RSS | **UNVERIFIED** | `qa/tier4_load.py` cancelled per user request to proceed with push & Render deployment |
| N/A | LLM-as-judge / CAPTCHA / LLM schemas | **N/A** | Deterministic rule+ML pipeline without LLMs or CAPTCHAs; replaced by `2.4`, `1.5`, and `2.2` |

---

## 2. Findings Register (Severity Ordered)

### BLOCKER
- **QA-01 (`BLOCKER`): Portal built for demo video is not on `origin/main` (T1)**
  - **Command & Excerpt:** `git diff e6a7fb5..feat/portal-catalogue --stat` -> `5 files changed, 1727 insertions(+), 381 deletions(-)` (`demo/index.html`, `demo/server.py`, `demo/static_facts.json`, `docs/portal_facts_for_script.md`, `VIDEO_SCRIPT.md`).
  - **Location:** `origin/main` (`e6a7fb5`) vs `feat/portal-catalogue` (`2da82f6`).
  - **Suggested Fix:** Merge `feat/portal-catalogue` -> `main` (or specify `feat/portal-catalogue` explicitly in `LINKS.txt`) once demo verification passes.
- **QA-02 (`BLOCKER`): Submission placeholders & missing video deliverable**
  - **Command & Excerpt:** `submission_package/LINKS.txt` contains `<PASTE_DRIVE_OR_VIDEO_LINK_HERE>` and `<PASTE_DRIVE_FOLDER_LINK_HERE>`; `SUBMISSION_CHECKLIST.md` cites missing `agentx_challenge1_demo.mp4`.
  - **Location:** `submission_package/LINKS.txt:3-4`, `SUBMISSION_CHECKLIST.md:9,25-26`.
  - **Suggested Fix:** Record demo video, upload Drive folder with public view, replace placeholders, submit via Team Leader.

### HIGH
- **QA-03 (`HIGH`): Windows drive-letter `--agent` paths crash `evaluate.py`**
  - **Command & Excerpt:** `python C:\...\evaluate.py --agent C:\...\agent.py` -> `AttributeError: 'NoneType' object has no attribute 'loader'`.
  - **Location:** `evaluate.py:103` (`path, _, name = spec.partition(":")`, starter kit file — do not edit for submission, invoke with relative paths).
  - **Suggested Fix:** Document invoking `--agent` with relative paths or `.`/`..` without `C:\` in `README_RUN.md`.
- **QA-04 (`HIGH`): `OverflowError` on `>308`-digit numbers wipes all recovered slots in `finish()`**
  - **Command & Excerpt:** `"9"*400` in `Agent.observe`/`finish()` -> `OverflowError: cannot convert float infinity to integer` inside `parsing.py:344` (`_current_number_value`), triggering `tracker.finalize failed safely` in `agent.py:180` and losing all slots.
  - **Location:** `parsing.py:344` (`int(round(val))`), `parsing.py:579`.
  - **Suggested Fix:** Guard `math.isfinite(val)` or cap digit token length in `_consume_number_token` / `_current_number_value`.
- **QA-05 (`HIGH`): Unhandled lone surrogate (`\ud800`) and `100k`-deep nested JSON drop server sockets**
  - **Command & Excerpt:** `POST /api/simulate` with `{"text":"\ud800"}` or 100k `[` brackets -> server closed socket without HTTP response (`post_lone_surrogate: [null, ""]`, `DEEP_100K_JSON_STATUS: NO_RESP_OR_DROPPED`). Also `10 MB` POST body returned `200` with `20.9 MB` JSON (`post_10mb`).
  - **Location:** `demo/server.py:214,263-268`.
  - **Suggested Fix:** Enforce `MAX_BODY_BYTES` (e.g., `65536`), catch `(ValueError, RecursionError)` on `json.loads`, and encode errors / sanitize surrogates in `_send_json`.
- **QA-06 (`HIGH`): Windows duplicate-port server bind silently succeeds instead of failing**
  - **Command & Excerpt:** Running a second `python demo/server.py --port 8094` while port `8094` was bound timed out running silently instead of failing with `Address already in use` due to Windows `SO_REUSEADDR`.
  - **Location:** `demo/server.py:285` (`ThreadingHTTPServer`).
  - **Suggested Fix:** Set `allow_reuse_address = False` (or `SO_EXCLUSIVEADDRUSE` on `os.name == "nt"`).
- **QA-07 (`HIGH`): Adversarial `100k`-word stream of unknown words takes `123s` (`1.23 ms/word`)**
  - **Command & Excerpt:** `qa/tier2_audit.py` `100k_stream_ms: 123046.31` (100,000 `"filler"` words).
  - **Location:** `parsing.py:214-242` (`_fuzzy_lookup` linear scan per `>=5`-char unknown token not in `stopwords`).
  - **Suggested Fix:** Pre-filter by character-set/length buckets or skip fuzzy lookup once token count exceeds an interactive threshold.

### MEDIUM
- **QA-08 (`MEDIUM`): False/stale claims in `VIDEO_SCRIPT.md`, `PROGRESS.md`, and local `QA_PREP.md`**
  - **Location & Excerpt:** T1 `VIDEO_SCRIPT.md:29` claims `BaselineAgent` returns `P0506` (observed `None`); T2 `VIDEO_SCRIPT.md` omits `#catalogue` tab; `PROGRESS.md:9` states `436 words` (`ABSTRACT.md` is `431`); local dirty `M QA_PREP.md` restores pre-`c1f4acc` `VERIFY` & `feat/v1.0` text.
  - **Suggested Fix:** Discard local `QA_PREP.md` changes (`git checkout -- QA_PREP.md`), align `VIDEO_SCRIPT.md` with `#catalogue` if showcasing it, and keep `PROGRESS.md` consistent.
- **QA-09 (`MEDIUM`): Huge `Content-Length` causes `self.rfile.read(length)` to block handler thread**
  - **Command & Excerpt:** `POST /api/simulate` with `Content-Length: 999999999999` and `{}` body timed out client (`[null, ""]`), though `ThreadingHTTPServer` served parallel clients (`concurrent_during_slowloris_10s: 200`).
  - **Location:** `demo/server.py:255-263`.
  - **Suggested Fix:** Reject `length > 65536` with HTTP `413` / `400` and configure `request.settimeout(...)`.
- **QA-10 (`MEDIUM`): Missing price cue after `"no wait"` retains previous price (`5000`); `"1e9"` ignored**
  - **Command & Excerpt:** `["black","shoes","under","5000","no","wait","2000"]` -> `max_price: 5000` (because `2000` after `"no wait"` lacked a pre/post price cue); `num_1e9` -> `max_price: null`.
  - **Location:** `parsing.py:578-592`.
- **QA-11 (`MEDIUM`): `holdout` monotonicity violation & missing `-nosniff` security header**
  - **Location:** `parsing.py` (`holdout` had `1` candidate-count jump without correction cue, `typo` accuracy `6/10`); `demo/server.py:213-219` lacks `X-Content-Type-Options: nosniff`.

### LOW
- **QA-12 (`LOW`): Accessibility & UX polish gaps in `demo/index.html`**
  - **Locations:** Tabs lack `role="tab"`/`aria-selected` (`demo/index.html:495-502`), CSS lacks `@media (prefers-reduced-motion)` (zero matches), `15` touch targets `< 44px` on `390x844` mobile (`33–40px` height), and `README*.md` use `cd IIT` instead of repo folder `ps1-anticipatory-commerce`, plus 3 local `E:\Software\IIT...` strings in `PUSH_LOG.md`/`DOC_ISSUES_B.md`.

---

## 3. T1 vs T2 Summary
- **T1 (`origin/main`, `e6a7fb5`):** Legacy 1-page UI with `#gateMode` selector (`Preview Gate ON`), 4 tabs fewer, literal `` `BaselineAgent` `` backticks, hard-coded `"1074"`, `/favicon.ico` 404.
- **T2 (`feat/portal-catalogue`, `2da82f6`):** 6-tab portal (`#live`, `#catalogue`, `#benchmarks`, `#robustness`, `#how`, `#cost`), `/api/catalogue` + `/api/metrics` + `/favicon.ico` 204, `finish()` final step, `speedSelect`/`Replay`, full product answer cards + `20/20` (`seed=7`) `Try as request`. **Core agent/parser files are identical** (`0` diff).

## 4. Top 5 Fixes by Value (Report-Only — Not Applied)
1. Sync/merge `feat/portal-catalogue` -> `main` (or pin `LINKS.txt`) and fill Drive/Video links (`submission_package/LINKS.txt`, `agentx_challenge1_demo.mp4`).
2. Add `MAX_BODY_BYTES`, surrogate/recursion guards, and `X-Content-Type-Options: nosniff` in `demo/server.py`.
3. Add `allow_reuse_address = False` (Windows port conflict detection) in `demo/server.py`.
4. Guard non-finite / `>12`-digit numbers in `parsing.py` (only if unfreezing core files for Round 2).
5. Restore clean `QA_PREP.md` and keep `VIDEO_SCRIPT.md` aligned with the deployed portal tabs.

## 5. UNVERIFIED Items
- **Tier `4.1`–`4.3`** (1M-word throughput, 5,000-cycle `tracemalloc`, 1/5/10/25/50 concurrency server load, RSS growth): cancelled mid-run per user request.
- **Web Speech `Mic` live voice audio** & **actual `Python 3.9` interpreter execution** (`Python 3.12.10` used locally).
