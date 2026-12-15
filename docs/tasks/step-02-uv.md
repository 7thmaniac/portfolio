# Step 2 — uv: reproducible Python environment
 
> Task file for one step. The big picture lives in `docs/PROGRESS.md`.
> Status: **Done** (PC + laptop) · Started: 2026-12-14 · Finished: 2026-12-14
> Commits: `c4317fe` docs · `eb769ce` pyproject + uv.lock · `b7c9d39` config → pyproject · `6872e6b` remove requirements
 
---
 
## 1. Goal
 
Replace `pip` + `.penv` + `requirements*.txt` with **uv**. All of the backend's Python setup will live in two files in `backend/`:
 
- `pyproject.toml`: what the project **needs** (Python version, direct dependencies, dev tools, and the pytest/mypy settings)
- `uv.lock`: the **exact** versions uv picked, with hashes, for every platform
 
After this step, a fresh clone runs with `uv sync` and `uv run pytest` on Windows, Mac and Linux.
 
## 2. Why
 
- **`pip freeze` mixes two things.** `requirements.txt` lists 8 packages, but we only asked for 4 (`Django`, `djangorestframework`, `psycopg[binary]`, `python-dotenv`). `asgiref`, `sqlparse`, `tzdata` and `psycopg-binary` came along with them. Six months from now nobody knows which lines we can remove.
- **`requirements.txt` was made on Windows.** `tzdata` is only needed on Windows (Django asks for it with `sys_platform == 'win32'`), but the file installs it everywhere. `uv.lock` is a **universal** lockfile: it resolves for every OS at once and keeps those conditions (markers).
- **Hashes.** `uv.lock` stores a hash for every file it downloads. If PyPI ever served a different file for the same version, the install would fail instead of quietly installing it. (Supply-chain safety.)
- **One config file.** `pytest.ini` + `mypy.ini` (+ a `ruff.toml` later) → one `pyproject.toml`.
- **uv can install Python itself** and makes the venv for us. CI (Step 5) and Docker (Step 4) will use the same commands.
- **Speed.** uv is written in Rust and keeps a global cache, so reinstalls take seconds.
 
## 3. Starting state (checked 2026-12-14, read-only)
 
- `backend/requirements.txt`: `asgiref 3.13.0`, `Django 5.2.20`, `djangorestframework 3.18.3`, `psycopg 3.3.9`, `psycopg-binary 3.3.9`, `python-dotenv 1.2.4`, `sqlparse 0.6.1`, `tzdata 2026.6`
- `backend/requirements-dev.txt`: `-r requirements.txt`, `pytest 9.2.0`, `pytest-django 4.14.0`, `ruff 0.17.6`, `mypy 1.19.1`, `django-stubs 5.2.9`
- `backend/pytest.ini`: `DJANGO_SETTINGS_MODULE=config.settings` (no final newline)
- `backend/mypy.ini`: strict, django plugin, `exclude = (^\.penv/|/migrations/)`, `[mypy-tests.*] disallow_untyped_defs = False`
- **There is no `ruff.toml`.** Ruff runs on its defaults, so there is nothing to move.
- `.gitignore` already has `.venv/` (any depth), so `backend/.venv/` will be ignored. It also still has an old `db.sqlite` line next to `db.sqlite3` (harmless).
- Old caches at the root and in `backend/` (all ignored): `.mypy_cache`, `.pytest_cache`, `.ruff_cache`.
 
## 4. Direct vs transitive dependencies
 
| In `pyproject.toml` (we asked for it) | Comes along with it (only in `uv.lock`) |
| --- | --- |
| `django` | `asgiref`, `sqlparse`, `tzdata` (Windows only) |
| `djangorestframework` | (`django`) |
| `psycopg[binary]` | `psycopg-binary` (that's what `[binary]` means), `typing-extensions`, `tzdata` (Windows only) |
| `python-dotenv` | — |
| **dev:** `pytest`, `pytest-django`, `ruff`, `mypy`, `django-stubs` | `pluggy`, `iniconfig`, `mypy-extensions`, `django-stubs-ext`, `types-pyyaml`, … |
 
**Version rule:** `pyproject.toml` says what's **allowed**, `uv.lock` says what's **installed**.
We use `~=` ("compatible release"): `django~=5.2.20` means `>=5.2.20, <5.3`. It stays on the 5.2 LTS line and still gets security patches when we run `uv lock --upgrade`.
 
## 5. Steps
 
### Part A — Clean, green state (old way, one last time)
```powershell
cd D:\portfolio
git pull
cd backend
pytest
ruff check .
mypy .
git status
```
- [x] `git pull` → "Already up to date."
- [x] `pytest` → **25 passed**, `rootdir: D:\portfolio\backend`, `configfile: pytest.ini`
- [x] `ruff check .` → All checks passed!
- [x] `mypy .` → Success: no issues found in **9** source files
- [x] `git status` → working tree clean
 
Write these numbers down (25 tests, 9 files). They are the signals we compare after every change.
 
### Part B — Install uv (machine setup, no repo change)
1. Open a new PowerShell (outside VS Code is fine) and run **one** of these:
   ```powershell
   winget install --id=astral-sh.uv -e
   ```
   or, if winget is blocked by policy:
   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```
2. **Close and reopen** VS Code (it only reads the new PATH when it starts).
3. Check:
   - [x] `uv --version` → `uv 0.13.15` on PC
   - [x] `uv python list` → shows your installed `3.13.17`
4. Optional, recommended: your project is on `D:` and uv's cache is on `C:`. Hard links don't work across drives, so uv prints *"Failed to hardlink files; falling back to full copy"*. That's harmless. To make copying the default and silence it:
   ```powershell
   [Environment]::SetEnvironmentVariable("UV_LINK_MODE", "copy", "User")
   ```
   Restart VS Code again afterwards.
 
### Part C — Turn off the old venv and pin Python
VS Code activates `.penv` automatically. With it active, `uv` prints a warning that `VIRTUAL_ENV` doesn't match `.venv` and ignores it. Turn it off:
```powershell
deactivate
cd D:\portfolio\backend
uv python pin 3.13
Get-Content .python-version
```
- [x] The prompt no longer shows `(.penv)`
- [x] `.python-version` contains `3.13` (uv writes UTF-8, unlike `echo >`)
 
### Part D — `pyproject.toml` (dependencies only) → lock → sync
1. `New-Item pyproject.toml -ItemType File` → `code pyproject.toml` → **type** it:
   ```toml
   [project]
   name = "portfolio-backend"
   version = "0.1.0"
   description = "Django + DRF API for Sasank Varanasi's portfolio storefront"
   requires-python = "==3.13.*"
   dependencies = [
       "django~=5.2.20",
       "djangorestframework~=3.18.3",
       "psycopg[binary]~=3.3.9",
       "python-dotenv~=1.2.4",
   ]
 
   [dependency-groups]
   dev = [
       "pytest~=9.2.0",
       "pytest-django~=4.14.0",
       "ruff~=0.17.6",
       "mypy~=1.19.1",
       "django-stubs~=5.2.9",
   ]
   ```
   No `[build-system]` on purpose: this is an **application**, not a library. Without one, uv installs the dependencies but doesn't try to build or install the project itself.
2. Save (Ctrl + S). Then:
   ```powershell
   uv lock
   ```
   - [x] `Resolved N packages`, and a new `uv.lock`. Open it, find `name = "tzdata"`, and look for its `marker` with `sys_platform == 'win32'`.
3. ```powershell
   uv sync
   ````
   - [x] Creates `backend\.venv` and installs everything (the dev group is included by default)
4. Compare versions with the old file:
   ```powershell
   uv tree --depth 1
   ```
   - [x] Every package is the same version as in `requirements*.txt`, or a newer **patch** (e.g. 5.2.20 → 5.2.21). Write down anything that changed.
5. Same checks, now running through uv (old `pytest.ini`/`mypy.ini` are still being used):
   ```powershell
   uv run pytest
   uv run ruff check .
   uv run mypy .
   uv run python manage.py check
   ```
   - [x] 25 passed · ruff clean · mypy **9** files · no issues
   - If mypy reports hundreds of files or errors inside `.venv`, stop and paste the output.
6. Is `.venv` ignored?
   ```powershell
   git check-ignore -v .venv/
   git status
   ```
   - [x] `.gitignore:1:.venv/	.venv/`
   - [x] `git status` shows only `.python-version`, `pyproject.toml`, `uv.lock` as new
7. Commit:
   ```powershell
   git add .python-version pyproject.toml uv.lock
   git commit -m "Add pyproject.toml and uv.lock; uv manages backend environment"
   ```
 
### Part E — Move pytest and mypy config into `pyproject.toml`
**Which file wins:** pytest reads `pytest.ini` first, mypy reads `mypy.ini` first. Both only look at `pyproject.toml` when the `.ini` file is gone. So: add the new sections → delete the old file → prove the new one is being read.
 
1. Add to the end of `pyproject.toml`:
   ```toml
   [tool.pytest.ini_options]
   DJANGO_SETTINGS_MODULE = "config.settings"
 
   [tool.mypy]
   python_version = "3.13"
   strict = true
   plugins = ["mypy_django_plugin.main"]
   exclude = ['^\.venv/', '/migrations/']
 
   [[tool.mypy.overrides]]
   module = "tests.*"
   disallow_untyped_defs = false
 
   [tool.django-stubs]
   django_settings_module = "config.settings"
   ```
   TOML notes: `true`/`false` are lowercase. Strings in single quotes are **literal**, so `\.` stays as regex `\.`. In double quotes you would need `"^\\.venv/"`. `[[...]]` means "one item in a list of tables", so you can add more overrides later.
2. pytest:
   ```powershell
   git rm pytest.ini
   uv run pytest
   ```
   - [x] Header says `configfile: pyproject.toml`, **25 passed**
3. mypy:
   ```powershell
   git rm mypy.ini
   uv run mypy .
   ```
   - [x] Success: no issues found in **9** source files
4. **Prove mypy is really reading the new config** (red → green, like a test):
   - Comment out the three `[[tool.mypy.overrides]]` lines with `#` → save → `uv run mypy .`
   - [x] 🔴 Errors in `tests/test_env.py` like *"Function is missing a return type annotation"*
   - Uncomment them → save → `uv run mypy .`
   - [x] 🟢 Success, 9 files
5. `uv run ruff check .` · `uv run python manage.py check` → both clean
6. Commit:
   ```powershell
   git add pyproject.toml
   git status            # pyproject modified, pytest.ini + mypy.ini deleted
   git commit -m "Move pytest and mypy config into pyproject.toml"
   ```
 
### Part F — Remove requirements files, switch VS Code, clean up
1. ```powershell
   git rm requirements.txt requirements-dev.txt
   uv sync
   uv run pytest
   ````
   - [x] 25 passed (nothing depended on those files)
2. ```powershell
   git commit -m "Remove requirements files; uv.lock is the source of truth"
   git log --oneline -4      # check messages BEFORE pushing
   git push
   ````
3. VS Code: Ctrl + Shift + P → **Python: Select Interpreter** → **Enter interpreter path** → `D:\portfolio\backend\.venv\Scripts\python.exe`
   - [x] Open a new terminal: the prompt shows `(portfolio-backend)` or `(.venv)`, not `(.penv)`
4. Delete the old stuff (all ignored, so no commit). Close every terminal using `.penv` first:
   ```powershell
   cd D:\portfolio
   Remove-Item -Recurse -Force .penv, .mypy_cache, .pytest_cache, .ruff_cache
   Remove-Item -Recurse -Force backend\.mypy_cache, backend\.pytest_cache, backend\.ruff_cache
   ```
   (`db.sqlite3` at the root can go too; it's empty and Step 3 moves to Postgres.)
5. Last proof from a clean cache:
   ```powershell
   cd backend
   uv run pytest
   uv run ruff check .
   uv run mypy .
   ```
   - [x] 25 · clean · 9 files
 
### Part G — Tell Claude "check"
- [x] Claude reads `D:\portfolio` (read-only): `pyproject.toml`, `uv.lock` markers, `.python-version`, no `.ini`/`requirements` files, `.penv` gone
 
### Part H — Update docs and commit
- [x] Copy this file to `docs/tasks/step-02-uv.md` in the repo; update `docs/PROGRESS.md` (stack table: uv version; §3 activation → `uv run`; §6 cheat-sheet; tick Step 2)
- [x] `git commit -m "Docs: Step 2 (uv) done"` → `git push`
 
### Part I — Laptop (next time you use it)
- [x] Install uv (Part B) → `cd E:\portfolio` → `git pull`
- [x] `cd backend` → `uv sync` → `uv run pytest` → 25 passed
- [x] VS Code interpreter → `E:\portfolio\backend\.venv\Scripts\python.exe` → delete `E:\portfolio\.penv`
- [x] Laptop has Python 3.13.14; `.python-version` says `3.13`, so it's fine. (uv can also install its own: `uv python install 3.13`.)
 
## 6. Done when
 
- `backend/` has `pyproject.toml`, `uv.lock`, `.python-version`; no `pytest.ini`, `mypy.ini`, `requirements*.txt`
- `uv run pytest` (25) · `uv run ruff check .` · `uv run mypy .` (9 files) all green on the PC
- `.penv` and old caches deleted; VS Code uses `backend\.venv`
- 3–4 small commits pushed; `PROGRESS.md` updated
 
## 7. New working rules after this step
 
- **No activation needed.** From `backend/`: `uv run pytest`, `uv run ruff check .`, `uv run mypy .`, `uv run python manage.py …`
- **Add a package:** `uv add <pkg>` (runtime) or `uv add --dev <pkg>` → updates `pyproject.toml` **and** `uv.lock` → commit both together.
- **Upgrade:** `uv lock --upgrade-package django` (one) or `uv lock --upgrade` (all, within the `~=` ranges) → run checks → commit.
- **Never** edit `uv.lock` by hand. Never `pip install` into `.venv`.
- `uv` commands only work inside `backend/` (that's where `pyproject.toml` is). From the root: `uv run --directory backend pytest`.
 
## 8. What this step teaches (interview angle)
 
- **Manifest vs lockfile:** `pyproject.toml` = intent (ranges), `uv.lock` = exact resolution. Same idea as `package.json` / `package-lock.json`, `Cargo.toml` / `Cargo.lock`.
- **Direct vs transitive dependencies:** `pip freeze` flattens them, so you can't tell which ones you can safely remove.
- **Universal lockfile + environment markers:** one lock for Windows, Mac, Linux (`tzdata; sys_platform == 'win32'`).
- **Supply-chain safety:** hashes in the lock; pinning reduces surprise upgrades.
- **Standards:** PEP 621 (`[project]` metadata), PEP 735 (`[dependency-groups]`), PEP 440 (`~=` compatible release).
- **Config precedence:** tools pick the first config file they find; a leftover `.ini` silently overrides `pyproject.toml`. Prove it with `configfile:` in the pytest header and a red → green mypy check.
- **Application vs library packaging:** no `[build-system]` for an app that's deployed, not published.
- **Hard links vs copies:** why uv warns across drives (`C:` cache → `D:` project).
- **Reproducibility:** same commands on laptop, CI and Docker → "works on my machine" goes away.
 
## 9. Notes / issues during this step
 
- uv version on PC: **0.13.15** · on laptop: installed 2026-12-14 (Part I done: `uv sync`, 25 passed, `.penv` removed)
- `UV_LINK_MODE=copy` set as a User env var on PC (uv cache on `C:`, project on `D:`). `[Environment]::SetEnvironmentVariable(..., "User")` saves it for **new** processes; `$env:X = ...` sets the current terminal only.
- `uv python list` warned about a broken Chocolatey shim `C:\ProgramData\chocolatey\bin\python3.13.exe` → `c:\python313\python.exe` (deleted; most likely replaced by the 3.13.17 install). Fixed in an **admin** shell with `choco uninstall python python3 python313 -n --skip-autouninstaller -y` (3/3). A first non-admin try with `--force-dependencies` failed with "Access denied" (nothing changed) and would also have pulled in `vcredist2015` → **name exact targets; avoid flags that widen scope.**
- `uv lock`: 25 packages (24 installed + the project itself, not installed because there's no `[build-system]`).
- Version changes (from `Compare-Object` of `pip freeze` vs `uv pip freeze`): `psycopg`/`psycopg-binary` 3.3.9 → **3.3.10**, `ruff` 0.17.6 → **0.17.7**. Everything else the same (`_` vs `-` spellings are the same package). `django-stubs-ext` 6.1.3 in both.
- `.penv` had an orphan `ast_serialize 0.13.1` (`Required-by:` empty; left over from the mypy downgrade). pip never removes leftovers; `uv sync` does.
- Lock markers seen: `tzdata` and `colorama` → `sys_platform == 'win32'`; `psycopg-binary` → `implementation_name != 'pypy'`. 94 sha256 hashes.
- Committed `eb769ce` **before** running the D5 checks; ran them afterwards (all green). Rule stays: checks first, then commit. (Unpushed → `git commit --amend` would have been fine to fix.)
- **Silent config typo #3:** `[[toolmypy.overrides]]` (missing dot) → valid TOML, ignored by mypy → 6 `no-untyped-def` errors in tests. That gave the 🔴 for free; fixing the dot → 🟢. Tools ignore unknown `[tool.*]` tables by design.
- `pyproject.toml` initially had no final newline; added by hand.
- New venv prompt is `(portfolio-backend)`, because uv uses the project `name` as the prompt.
 