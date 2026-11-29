# GitHub Push Log

Target remote: `origin` -> `https://github.com/Dhruvplaz-web/IIT.git`

## Checkpoints
| Phase / Task | Commit | Command | Status | Notes |
|---|---|---|---|---|
| Phase 1 | `0621ce4` | `git push -u origin main && git push -u origin feat/v1.0 && git push origin --tags` | FAILED | Sandbox blocks `msys-2.0` (`sh.exe` / `gh.exe auth git-credential`) with `0xC0000022` |
| Phase 2 | `c5e7dc8` | `git push origin HEAD` | FAILED | Sandbox blocks `sh.exe`/`gh auth` (`0xC0000022`) |
| Phase 3 | `75adaae` | `git push origin HEAD` | FAILED | Sandbox blocks `sh.exe`/`gh auth` (`0xC0000022`) |
| Task 1 (`main`) | `4fdd608` | `git push -u origin main && git push origin --tags` | FAILED | Same sandbox `0xC0000022` credential-helper block |

## Proof of Repo Completeness (Task 1)
- `git ls-files`: **15 / 15** required judge files tracked (`agent.py`, `parsing.py`, `lexicon.py`, `commit_policy.py`, `priors.json`, `risk_model.json`, `catalogue.csv`, `search.py`, `evaluate.py`, `dev.jsonl`, `README.md`, `ABSTRACT.md`, `NOTES.md`, `RESULTS.md`, `results/dev_log.jsonl`), `0` missing.
- `feat/v1.0` was fast-forward merged into `main` (`4fdd608`), so pushing `main` and `--tags` publishes the full `v1.0-safe` history.
- Fresh `git archive` export of `main` passed `python evaluate.py --agent agent.py`: `accuracy 1.000`, `SCORE 40.0`, `wrong commits 0`, `searches/request 1.00`, `latency 0.05 ms/word (p95 0.04 ms)`.

## Exact Error Output in Sandbox
```text
0 [main] sh (31692) E:\Codes\Git\usr\bin\sh.exe: *** fatal error - NtCreateDirectoryObject(\BaseNamedObjects\msys-2.0S5-2e93d2fed4fbd041): 0xC0000022
error: waitpid for 'C:\Program Files\GitHub CLI\gh.exe' auth git-credential get failed: No child processes
fatal: could not read Username for 'https://github.com': No such file or directory
```

## Exact Manual Commands to Run in a Normal PowerShell Window
```powershell
# 1. Verify or authenticate GitHub CLI
gh auth status
# If not logged in:
gh auth login

# 2. Push main and tags (feat/v1.0 is already fast-forward merged into main)
cd E:\Software\IIT\ps1-anticipatory-commerce
git push -u origin main
git push origin --tags

# 3. Verify fresh clone from GitHub in a temporary folder
$tmp = Join-Path $env:TEMP "iit_clone_check"
if (Test-Path $tmp) { Remove-Item -Recurse -Force $tmp }
git clone https://github.com/Dhruvplaz-web/IIT.git $tmp
cd $tmp
python evaluate.py --agent agent.py
cd E:\Software\IIT
Remove-Item -Recurse -Force $tmp
```
| Task 1 (`main`, unsandboxed) | `fd90119` | `git push -u origin main && git push origin --tags && git push -u origin feat/v1.0` | OK | Pushed `main`, `feat/v1.0`, and tags `v0.1-safe`, `v0.2-safe`, `v1.0-safe` to `https://github.com/Dhruvplaz-web/IIT.git`. Fresh `git clone` passed `run_cases.py` (10/10), `test_robustness.py` (6/6), and `evaluate.py` (1.000 / 40.0 / 0 wrong). |
