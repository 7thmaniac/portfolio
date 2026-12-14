# Step 1 — Restructure into `backend/` + cross-platform files
 
> Task file for one step. The big picture lives in `docs/PROGRESS.md`.
> Status: **Not started** · Started: — · Finished: —
 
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
- [ ] Prompt shows `(.penv) PS D:\portfolio>`
- [ ] `git pull` → "Already up to date."
- [ ] `pytest` → 25 passed
- [ ] `ruff check .` → All checks passed!
- [ ] `mypy .` → Success
- [ ] `git status` → "nothing to commit, working tree clean"
 
**Don't continue until all six are true.**
 
### Part B — See what Git tracks
- [ ] `git ls-files` → matches the list in section 3
 
### Part C — Move with `git mv`
- [ ] `New-Item backend -ItemType Directory`
- [ ] `git mv manage.py config tests pytest.ini mypy.ini requirements.txt requirements-dev.txt backend/`
- [ ] `git status` → **every** line says `renamed:` (e.g. `renamed: config/env.py -> backend/config/env.py`)
- [ ] `Get-ChildItem` at root shows: `.penv`, `backend`, `docs`, `.env`, `.env.example`, `.gitignore`, `docker-compose.yml`, `README.md` (+ `.vscode`, `db.sqlite3` if present; both ignored)
- [ ] `Get-ChildItem backend` shows: `config`, `tests`, `manage.py`, `mypy.ini`, `pytest.ini`, `requirements.txt`, `requirements-dev.txt`
 
If `git mv` says **"not under version control"**: that file was never committed. Stop and check `git status`.
If it says **"destination exists"**: a `backend/` folder already has that file. Stop and look before continuing.
 
### Part D — Prove nothing broke (run from `backend/`)
- [ ] `cd backend` → prompt `(.penv) PS D:\portfolio\backend>`
- [ ] `pytest` → **25 passed**, header shows `rootdir: D:\portfolio\backend` and `configfile: pytest.ini`
- [ ] `ruff check .` → All checks passed!
- [ ] `mypy .` → Success: no issues found
- [ ] `python manage.py check` → System check identified no issues (0 silenced).
- [ ] `cd ..` (back to root)
 
If anything fails: **stop, don't commit**, paste the error.
 
### Part E — Cross-platform files (at the repo root)
- [ ] `New-Item .gitattributes -ItemType File` → `code .gitattributes` → type:
```
* text=auto eol=lf
*.ps1 text eol=crlf
*.bat text eol=crlf
*.png binary
*.jpg binary
```
- [ ] `New-Item .editorconfig -ItemType File` → `code .editorconfig` → type:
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
- [ ] Save both (Ctrl + S)
- [ ] VS Code → Extensions → install **EditorConfig for VS Code**
- [ ] `git add --renormalize .` → re-applies line endings to already-committed files
- [ ] `git status` → renames + 2 new files (+ maybe some files "modified" for line endings only; expected)
 
### Part F — Commit, push, verify history
- [ ] `git add -A`
- [ ] `git commit -m "Move Django project into backend/; add .gitattributes and .editorconfig"`
- [ ] `git log --oneline -3` → check the message **before** pushing
- [ ] `git push`
- [ ] `git status` → clean
- [ ] `git log --follow --oneline backend/config/env.py` → shows the old commits too (`c0d5215` etc.), not just the move
 
### Part G — Tell Claude "check"
- [ ] Claude reads `D:\portfolio` (read-only) and confirms the layout
 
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
 
- (write anything unexpected here)
 
## 10. Starter message for the new chat
 
> I'm continuing my portfolio project. Read `docs/PROGRESS.md` and `docs/tasks/step-01-restructure.md` in this project. We're on Step 1, Part A. Guide me hands-on in minute detail and check my folder (`D:\portfolio`, read-only) when I say "check".
 