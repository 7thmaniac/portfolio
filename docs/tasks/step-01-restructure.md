# Step 1 — Restructure into `backend/` + cross-platform files
 
> Task file for one step. The big picture lives in `docs/PROGRESS.md`.
> Status: **Done on PC** (laptop Part H pending) · Started: 2026-12-14 · Finished: 2026-12-14
> Commits: `4c87da2` untrack db.sqlite3 · `96bea9c` rename task file · `5d83e4d` move + cross-platform files · `f5b18ee` fix config typos
 
---
 
## 1. Goal
 
Move the Django project from the repo root into `backend/`, so the repo can hold `backend/` and `frontend/` side by side, **without losing Git history**. Add `.gitattributes` and `.editorconfig` so files look the same on Windows, Mac and Linux.
 
## 2. Why
 
- **Monorepo layout:** Next.js will live in `frontend/`; both halves belong to one product.
- **`git mv`** records each move as a rename, so `git log --follow` still shows a file's full history.
- **`.gitattributes`** stores text files with LF line endings. Windows CRLF endings break shell scripts inside Linux containers (Docker, CI).
- **`.editorconfig`** makes every editor use UTF-8, LF and the same indentation. It prevents the UTF-16 and spacing problems we hit earlier.
- **Do it now:** the project is ~15 files. Moving later, with models, migrations and CI paths, is much more work.
 
## 3. Starting state (verified 2026-12-14)
 
- Branch `main`, working tree clean, up to date with `origin/main` (last commit `1af2a46`)
- Checks green: `pytest` 25 passed · `ruff check .` clean · `mypy .` Success
- Tracked files at root: `.env.example`, `.gitignore`, `README.md` (empty), `config/` (`__init__`, `asgi`, `env.py`, `settings`, `urls`, `wsgi`), `docker-compose.yml`, `docs/PROGRESS.md`, `manage.py`, `mypy.ini`, `pytest.ini`, `requirements.txt`, `requirements-dev.txt`, `tests/` (`__init__.py`, `test_env.py`)
- Ignored, untracked: `.penv/`, `.env`, `.vscode/`, `db.sqlite3`, caches
 
## 4. What moves, what stays
 
| Moves to `backend/` | Stays at the root |
| --- | --- |
| `manage.py` | `docker-compose.yml` (will run db + backend + frontend) |
| `config/` | `.gitignore` (covers the whole repo) |
| `tests/` | `README.md` (describes the whole project) |
| `pytest.ini` | `.env`, `.env.example` (local settings for the whole stack) |
| `mypy.ini` | `docs/` (project-wide docs) |
| `requirements.txt` | `.penv/` (ignored; replaced by `backend/.venv` in Step 2) |
| `requirements-dev.txt` | |
 
## 5. Steps
 
### Part A — Clean, green state
Every new terminal:
```powershell
cd D:\portfolio
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.penv\Scripts\Activate.ps1
```
- [x] Prompt shows `(.penv) PS D:\portfolio>`
- [x] `git pull` → "Already up to date."
- [x] `pytest` → 25 passed
- [x] `ruff check .` → All checks passed!
- [x] `mypy .` → Success
- [x] `git status` → "nothing to commit, working tree clean"
 
**Don't continue until all six are true.**
 
### Part B — See what Git tracks
- [x] `git ls-files` → found two extras (`db.sqlite3` tracked; task file named `step-01-restructured.md`) → fixed in `4c87da2` and `96bea9c` before moving
 
### Part C — Move with `git mv`
- [x] `New-Item backend -ItemType Directory`
- [x] `git mv manage.py config tests pytest.ini mypy.ini requirements.txt requirements-dev.txt backend/`
- [x] `git status` → **every** line says `renamed:` (13 lines)
- [x] `Get-ChildItem` at root shows: `.penv`, `backend`, `docs`, `.env`, `.env.example`, `.gitignore`, `docker-compose.yml`, `README.md` (+ `.vscode`, `db.sqlite3` if present; both ignored)
- [x] `Get-ChildItem backend` shows: `config`, `tests`, `manage.py`, `mypy.ini`, `pytest.ini`, `requirements.txt`, `requirements-dev.txt`
 
If `git mv` says **"not under version control"**: that file was never committed. Stop and check `git status`.
If it says **"destination exists"**: a `backend/` folder already has that file. Stop and look before continuing.
 
### Part D — Prove nothing broke (run from `backend/`)
- [x] `cd backend` → prompt `(.penv) PS D:\portfolio\backend>`
- [x] `pytest` → **25 passed**, header shows `rootdir: D:\portfolio\backend` and `configfile: pytest.ini`
- [x] `ruff check .` → All checks passed!
- [x] `mypy .` → Success: no issues found in 9 source files
- [x] `python manage.py check` → System check identified no issues (0 silenced).
- [x] `cd ..` (back to root)
 
If anything fails: **stop, don't commit**, paste the error.
 
### Part E — Cross-platform files (at the repo root)
- [x] `New-Item .gitattributes -ItemType File` → `code .gitattributes` → final committed version (`f5b18ee`):
```
* text=auto eol=lf
*.ps1 text eol=crlf
*.bat text eol=crlf
*.png binary
*.jpg binary
*.jpeg binary
*.gif binary
*.ico binary
*.webp binary
```
- [x] `New-Item .editorconfig -ItemType File` → `code .editorconfig` → type:
```ini
root = true
 
[*]
charset = utf-8
end_of_line = lf
insert_final_newline = true
trim_trailing_whitespace = true
indent_style = space
indent_size = 4
 
[*.{js,jsx,ts,tsx,json,yml,yaml,css,html}]
indent_size = 2
 
[*.md]
trim_trailing_whitespace = false
```
- [x] Save both (Ctrl + S)
- [x] VS Code → Extensions → install **EditorConfig for VS Code**
- [x] `git add --renormalize .` → re-applies line endings to already-committed files (nothing changed; already LF)
- [x] `git status` → renames + 2 new files
- [x] Verify with `git check-attr text eol -- test.bat test.py test.svg` → `bat: crlf`, `py: lf`, `svg: text auto` (added after typos slipped through; fixed in `f5b18ee`)
 
### Part F — Commit, push, verify history
- [x] `git add -A`
- [x] `git commit -m "Move Django project into backend/; add .gitattributes and .editorconfig"` → `5d83e4d`
- [x] `git log --oneline -3` → check the message **before** pushing
- [x] `git push`
- [x] `git status` → clean
- [x] `git log --follow --oneline backend/config/env.py` → shows the old commits too (`c0d5215` etc.), not just the move
 
### Part G — Tell Claude "check"
- [x] Claude reads `D:\portfolio` (read-only) and confirms the layout (found the config typos)
 
### Part H — Laptop (next time you use it)
- [ ] `cd E:\portfolio` → `git pull`
- [ ] Activate `.penv` → `cd backend` → `pytest` → 25 passed
 
## 6. Done when
 
- `backend/` holds all Django files; root holds only shared files
- All four checks pass from `backend/`
- One commit pushed; `git log --follow` shows the old history
- `.gitattributes` and `.editorconfig` committed
- `docs/PROGRESS.md` updated: Step 1 ticked, **Now** = Step 2 (uv)
 
## 7. New working rule after this step
 
**All Django commands run from `backend/`:** `pytest`, `ruff`, `mypy`, `python manage.py …`
**Docker Compose and Git run from the root** (Git works from anywhere in the repo).
 
## 8. What this step teaches (interview angle)
 
- **Monorepo vs polyrepo:** one product with two apps = monorepo; independent projects = separate repos. Know the trade-offs (shared tooling and atomic cross-app changes vs simpler per-repo deploys).
- **Preserving history:** `git mv` + `git log --follow`; why history matters (blame, debugging, reviewing why a line exists).
- **Cross-platform consistency:** line endings (LF vs CRLF), encoding (UTF-8 vs UTF-16), and why they break containers and CI.
- **Safe refactoring:** start clean and green → one structural change → prove green again → commit. Same discipline as TDD's refactor step, applied to project structure.
- **Not rewriting pushed history:** shared history is a contract.
 
## 9. Notes / issues during this step
 
- `db.sqlite3` was **tracked**; `.gitignore` had `db.sqlite` (typo). Hidden because ignore rules don't apply to tracked files and the empty file never changed. Fixed with `git rm --cached` before the move.
- Task file had been committed as `step-01-restructured.md`; renamed with `git mv`.
- `.github/modernize/` exists (VS Code extension runtime files, self-ignored). Left alone; `.github/workflows/` goes next to it in Step 5.
- New files saved as CRLF before the EditorConfig extension was installed; Git stored LF anyway (`.gitattributes`). Converted working copies via VS Code status bar.
- Silent typos in committed config (`*.bat text eol-crlf`, `inseft_final_newline`, `{js, jsx}`), plus `*.svg binary` (SVG is text). Caught by reading the files and proven with `git check-attr` (red → green) → `f5b18ee`.
- `git log --follow --name-status` showed `C100 README.md → config/env.py`: empty files are 100% similar, so `--follow` overreaches. Real history of `env.py` starts at `4a30746`.
- Old caches remain at root (ignored); delete during Step 2 cleanup.
 
## 10. Starter message for the new chat
 
> (used to start Step 1) I'm continuing my portfolio project. Read `docs/PROGRESS.md` and `docs/tasks/step-01-restructure.md` in this project. We're on Step 1, Part A. Guide me hands-on in minute detail and check my folder (`D:\portfolio`, read-only) when I say "check".
>
> **Next chat (Step 2):** I'm continuing my portfolio project. Read `docs/PROGRESS.md` in this project. Step 1 is done on the PC; we're starting Step 2 (uv). Write `docs/tasks/step-02-uv.md` first, then guide me hands-on in minute detail and check my folder (`D:\portfolio`, read-only) when I say "check".
 