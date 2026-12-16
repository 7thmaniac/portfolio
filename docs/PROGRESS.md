# Portfolio — Progress, Decisions & Runbook

> Single source of truth for this project. Read this first in every new chat or on a new machine.
> Update it at the end of every session: tick what's done, move **Now**, add decisions with a one-line *why*.

**Last updated:** 2026-12-16 (Step 4 done on PC; laptop Part J pending; Step 4b next)
**Task files:** one per step in `docs/tasks/` (done: `step-01-restructure.md`, `step-02-uv.md`, `step-03-env-settings.md`, `step-04-docker.md` (PC); next: `step-04b-vault.md`, to be written) · testing checklist: `docs/testing-map.md`
**Repo:** https://github.com/7thmaniac/portfolio
**Owner:** Sasank Varanasi

---

## 1. Goal

A **storefront-style portfolio** (think Amazon browsing) for Sasank Varanasi, SDE:

- Browse every project by category, tech, and type; each project has its own page (story, decisions, screenshots, demo, code).
- Categories: **experience rebuilds** (24 resume projects), **personal projects**, **AI projects**, **products** (CodeFiend — "coming soon" until public).
- Every project lives in **its own GitHub repo** and deploys separately; this repo is the **hub** (storefront).
- All projects share **one header and look** (shared header component + design tokens), so the whole thing feels like one product.
- Secondary goal: **learn and recall software engineering concepts** while building, and turn each step into interview stories.
- **Product vision (2026-12-15):** this is a real product, not a hobby site: (1) showcase of my projects, and (2) a **paid learning platform** where learners practise real production-environment issues (DNS, failover, crash loops, disk pressure…) in isolated sandboxes. Treated as the same product as the earlier "community learning platform" idea. Time is not the constraint; quality and realism are.

### Success criteria
- [ ] Live at my own domain (`sasankvaranasi.dev` or similar), fast, with working link previews on LinkedIn/Slack.
- [ ] Anyone can clone and run it with `docker compose up` (or `uv sync` + `npm install`) on Windows, Mac, or Linux.
- [ ] CI green on every push (lint, types, tests, build).
- [ ] First project (MediaWorks rebuild) linked and using the shared header.

---

## 2. Stack (decided)

| Area | Choice | Version | Why |
| --- | --- | --- | --- |
| Backend framework | Django (headless) + Django REST Framework | Django **5.2 LTS** (5.2.20), DRF 3.18.3 | LTS = security fixes until **Apr 2028**; matches my real experience (Django/DRF) |
| Frontend | Next.js (React + TypeScript + Tailwind) | latest stable at setup | Static generation = full HTML for SEO and link previews; same stack as CodeFiend; React matches my resume |
| Python | CPython | **3.13** (3.13.17 PC, 3.13.14 laptop) | Supported to **Oct 2029**; same on PC, laptop, Render |
| Database (local) | PostgreSQL in Docker | **18.7** (`postgres:18`) | Matches production exactly |
| Database (prod) | Neon (serverless Postgres) | **18.7**, AWS **us-east-1** (N. Virginia) | Free tier, no expiry, scale-to-zero |
| Container image | `python:3.13.18-slim-trixie` + uv `0.13.15` (multi-stage) | digests `168d3a5d…` / `9e1afff0…` | Debian 13 slim (glibc → wheels work; Alpine/musl rejected); patch pinned for reproducible rebuilds |
| WSGI server (prod) | gunicorn | **27.0.1** | Pre-fork workers (`WEB_CONCURRENCY`); runs only on Linux → tested in the container. `--no-control-socket` (non-root, no home) |
| Backend hosting | Render (web service) | free tier | Free; keep-awake ping on `/healthz` |
| Frontend hosting | Vercel | free (Hobby) | Native Next.js support; static pages never sleep |
| DB driver | psycopg 3 (`psycopg[binary]`) | 3.3.10 | Modern driver; binary wheels on Windows |
| Config | own `config/env.py` reading **only** the process environment | — | 12-factor; the app never knows the source. Runner injects now (`uv run --env-file`), Vault from Step 4b, Vault + External Secrets in all clusters. python-dotenv removed 2026-12-15. |
| Package/env manager | uv | **0.13.15** (PC) | Universal lockfile with hashes, installs Python itself, `sync` removes drift, fast |
| Lint/format | ruff | 0.17.7 | One fast tool for lint + format + import sorting |
| Types | mypy strict + django-stubs | mypy **1.19.x** + django-stubs **5.2.9** (must match Django 5.2) | Catches type bugs before running |
| Tests | pytest + pytest-django | 9.2.0 / 4.14.0 | Readable tests, fixtures, parametrize |
| Repo layout | Monorepo: `backend/` + `frontend/` | — | One product, two apps; other projects stay in separate repos |

### Rejected alternatives (see `docs/adr/` once written)
- **HTMX instead of React** — great tool, but doesn't exercise my React experience or the API/frontend concepts I want to show.
- **React + Vite SPA** — weak SEO/link previews without pre-rendering.
- **Django 6.1** — newer but shorter support; LTS preferred for a site meant to run unattended.
- **Render free Postgres** — deleted after 30 days; Neon free has no expiry.
- **Pydantic in this repo** — Django forms/DRF already validate; Pydantic belongs in the FastAPI project repos.
- **One giant monorepo of all projects** — recruiters browse per project; each project gets its own repo.

---

## 3. Machines & environment

| | PC (desktop) | Laptop |
| --- | --- | --- |
| Repo path | `D:\portfolio` | `E:\portfolio` |
| Python | 3.13.17 (user install, no per-user `py` launcher; uses existing all-users launcher) | 3.13.14 |
| uv | 0.13.15; `UV_LINK_MODE=copy` (User env var) | 0.13.x; `UV_LINK_MODE=copy` |
| Virtualenv | `backend\.venv` (uv; prompt `(portfolio-backend)`) | `backend\.venv` (uv) |
| Docker | Engine **29.10.1**, Compose **v5.8.1** (2026-12-16); publishes on IPv4 **and** IPv6; default stop grace period measured **3 s** | Desktop (check version at Part J); binds IPv4 only (`0.0.0.0:5432`) |
| Native Postgres | none | `postgresql-x64-17` service **Stopped, Manual** (would steal port 5432) |
| RAM | 32 GB (dev) | 64 GB (staging VMs, ~32 GB used) |
| Windows | ? | Assumed Pro/Enterprise → Hyper-V (verify with `winver`) |
| Shell | **Windows PowerShell 5.1** in VS Code (no `utf8NoBOM`; mojibake for `…`). PowerShell 7 optional upgrade | PowerShell in VS Code |

### Run things (no activation needed)
```powershell
cd D:\portfolio\backend               # E:\portfolio\backend on laptop
uv sync                               # make .venv match uv.lock exactly
uv run pytest                         # uv run <cmd> uses backend\.venv
```
VS Code interpreter: `backend\.venv\Scripts\python.exe` (it auto-activates `(portfolio-backend)` in new terminals; harmless).

### Local `.env` (never committed; template is `.env.example`)
Django does **not** read it. Docker Compose reads it for `POSTGRES_*`; pass it to Django only on purpose: `uv run --env-file ../.env …` (forward slashes; uv drops backslashes). With no env at all, the safe defaults in `settings.py` match this file, so plain `uv run …` works locally.
```
DJANGO_SECRET_KEY=dev-only-change-me
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
POSTGRES_USER=portfolio
POSTGRES_PASSWORD=portfolio
POSTGRES_DB=portfolio
DATABASE_URL=postgres://portfolio:portfolio@localhost:5432/portfolio
```
- No `$` in values (Compose interpolates `$name`), or quote them.
- VS Code: `.vscode/settings.json` → `"python.terminal.useEnvFile": false` (otherwise every terminal gets `.env` injected).

### Neon (production DB)
- Organization: **Sasank** · Project: **portfolio** · Branch: **production** · Database: **neondb**
- Two connection strings stored **outside the repo** (password manager / `Documents\secrets`):
  - **Pooled** (`-pooler` in host) → app's `DATABASE_URL` on Render
  - **Direct** (no `-pooler`) → `migrate` only
- Both end with `?sslmode=require&channel_binding=require`
- Settings to add at deploy: `CONN_MAX_AGE=300`, `CONN_HEALTH_CHECKS=True`, `DISABLE_SERVER_SIDE_CURSORS=True` (PgBouncer transaction mode)
- Free plan: 100 CU-hours/project/month; scale-to-zero after 5 min → **keep-awake ping must not touch the DB**

---

## 4. Repository layout

### Current (after Step 4, commit `93b07b8`)
```
portfolio/
├── backend/
│   ├── config/        (__init__, asgi, env.py, settings, urls, views.py, wsgi)
│   ├── tests/         (__init__.py, test_env.py, test_healthz.py)
│   ├── manage.py
│   ├── pyproject.toml (deps incl. gunicorn, dev group, pytest + mypy + django-stubs config)
│   ├── uv.lock · .python-version (3.13)
│   ├── Dockerfile     (base · builder · builder-dev · dev · runtime)
│   ├── .dockerignore
│   └── .venv/         (ignored)
├── docs/              (PROGRESS.md, testing-map.md, tasks/step-01…04)
├── docker-compose.yml (db · migrate · backend)
├── .gitattributes · .editorconfig · .gitignore
├── .env.example · README.md (empty)
├── .github/modernize/ (VS Code extension runtime files; self-ignored, not ours)
└── .env               (ignored)
```

### Target (after Steps 1–2 and Milestone 3)
```
portfolio/
├── backend/
│   ├── config/  (settings, urls, env.py, views.py for /healthz)
│   ├── apps/    (experience, projects, profiles — added in Milestone 1)
│   ├── tests/
│   ├── manage.py
│   ├── pyproject.toml   (deps + pytest/ruff/mypy config)
│   ├── uv.lock
│   ├── .python-version  (3.13)
│   └── Dockerfile
├── frontend/            (Next.js + TS + Tailwind)
├── docs/
│   ├── PROGRESS.md      (this file)
│   └── adr/             (architecture decision records)
├── docker-compose.yml   (db + backend + frontend)
├── .github/workflows/ci.yml
├── .gitattributes · .editorconfig · .gitignore
├── .env.example
└── README.md            (Quickstart)
```

---

## 5. Conventions (how we work)

**Process**
- **TDD**: one test → 🔴 red (watch it fail) → 🟢 green (least code) → 🔵 refactor (tests stay green).
- A test that passes immediately: keep it as a regression guard, but **prove it can fail** (break the code on purpose).
- **Full scope on every topic:** when a step touches a topic (testing, secrets, Docker, CI…), cover all its varieties and scenarios, not only what the step needs. Testing checklist: `docs/testing-map.md`.
- **All checks pass before every commit:** `uv run pytest` · `uv run ruff check .` · `uv run mypy .` (run them *before* `git commit`, not after)
- **Small commits**; **formatting commits separate from logic commits**.
- Commit message = what changed (+ why if not obvious).
- `git pull` before starting on either machine; push when stopping.

**Code**
- SOLID and DRY where they fit; **KISS/YAGNI** — no abstraction until a second use exists.
- Constants live **next to the code that uses them**; module-private names start with `_` (e.g. `_TRUE_VALUES`). No global `constants.py`.
- `is None` (never `== None`); sets/frozensets for membership checks.
- Type hints everywhere (mypy strict); tests may omit return types.
- Imports: stdlib · third-party · local, one blank line between groups; two blank lines before top-level defs (ruff fixes it).

**Windows gotchas (learned the hard way)**
- Never create files with `echo > file` or `> file` in PowerShell → **UTF-16**, Python can't read it. Use `New-Item file -ItemType File` or VS Code.
- No more `pip`/`requirements.txt`: `uv add <pkg>` / `uv add --dev <pkg>`; if a platform needs a requirements file, generate it with `uv export`.
- New user env vars and PATH changes only reach **newly started** programs → restart VS Code; `$env:X = ...` for the current terminal only.
- `&` runs a quoted path (`& "C:\...\python.exe" --version`); never two commands on one line without `;`. Use Tab completion for long paths.
- psql output stuck in a pager → press `q`; or add `-P pager=off`.
- `--mount type=bind` needs the host folder to exist; `-v` creates it.
- PS 5.1 has no `utf8NoBOM`, and `-Encoding UTF8` writes a BOM. To rewrite a file: `[IO.File]::WriteAllText($fullPath, $text, [Text.UTF8Encoding]::new($false))`.
- `$LASTEXITCODE` = the **last** native program's exit code: check it right after the command. A filter (`| Select-String`) can hide an error message completely.
- In PowerShell format strings, a tab is `` `t `` (backtick), not `\t`.
- Pasting a whole file can bring invisible whitespace (a space on every blank line) → `git diff --check` before committing.

**Git**
- Commit: code, `pyproject.toml`, `uv.lock`, `.python-version`, `.gitignore`, `.env.example`, `docs/`. Never edit `uv.lock` by hand.
- Ignore: `.penv/`, `.venv/`, `.env`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.mypy_cache/`, `.vscode/`, `db.sqlite3`.
- Move files with `git mv` so history follows (`git log --follow <file>`). Keep moves and edits in **separate commits** (rename detection is similarity-based).
- **Where to run what:** Django tools (`pytest`, `ruff`, `mypy`, `manage.py`) from `backend/`; Git and Docker Compose from the root.
- Test config, don't eyeball it: `git check-attr text eol -- <file>`, `git check-ignore -v <file>`, `git ls-files --eol <file>`.
- `git log -4` (with dash) limits count; `git log 4` means revision "4". Press `q` to leave the pager.
- Whitespace lint: `git diff --check` (unstaged) · `git diff --cached --check` (staged) · `git show --check HEAD` (a commit) · `git diff --no-index --check NUL <file>` (untracked file).
- **Amend only unpushed commits** (check `git status` says "ahead", not "up to date"). If it was pushed: `git reset --soft origin/main` + a new fix commit; never force-push `main`.

---

## 6. Command cheat-sheet

```powershell
# checks (run from backend/)
uv run pytest                 # all tests
uv run pytest -v              # one line per test
uv run ruff check .           # lint
uv run ruff check --fix .     # auto-fix lint (e.g. import order)
uv run ruff format .          # format code
uv run mypy .                 # type check
uv run python manage.py check # Django system checks

# dependencies (from backend/)
uv sync                        # .venv = uv.lock exactly (adds AND removes)
uv add <pkg> · uv add --dev <pkg>   # updates pyproject.toml + uv.lock → commit both
uv lock --upgrade-package <pkg>     # upgrade one, within its ~= range
uv tree --depth 1              # direct deps + versions
uv pip freeze                  # everything installed

# containers (from repo root)
docker compose up --build -d          # build (cached) + db → migrate → backend
docker compose ps -a                  # include exited one-shot jobs (migrate)
docker compose logs -f backend        # follow (Ctrl + C stops following, not the app)
docker compose logs -t backend        # with timestamps
docker compose run --rm backend pytest            # tests inside the container (linux)
docker compose exec backend python manage.py shell
docker compose config --quiet         # validate (prints nothing = OK; never paste full output with real secrets)
docker build --check backend          # lint the Dockerfile
docker build --target runtime -t portfolio-backend:runtime backend   # prod image
docker run --rm portfolio-backend:runtime id      # uid=10001(app)
docker history portfolio-backend:runtime --format "{{.Size}}`t{{.CreatedBy}}"
docker events --filter container=<name> --since 2m --until 0s     # what Docker did (kill/stop/die)

# database (from repo root)
docker compose up -d db
docker compose ps                     # wait for (healthy)
docker compose exec db psql -U portfolio -d portfolio -P pager=off -c "SELECT version();"
docker compose down                   # keeps data (named volume)
docker compose down -v                # DELETES local data
docker compose config                 # validate compose + show resolved values

# git
git status · git diff <file> · git log --oneline · git log --follow --oneline <file>
```

---

## 7. Done ✅

### Setup
- [x] GitHub repo `7thmaniac/portfolio`; cloned on PC (`D:\`) and laptop (`E:\`)
- [x] `.gitignore` (venvs, `.env`, caches, `.vscode/`)
- [x] Virtualenv `.penv`; pinned `requirements.txt` (runtime) + `requirements-dev.txt` (`-r requirements.txt` + dev tools)
- [x] Switched Django **6.1 → 5.2 LTS** (5.2.20)
- [x] `django-admin startproject config .`
- [x] Ruff formatting applied to Django-generated files (separate commit)
- [x] Python **3.13** on PC (fixed: installer rolled back because a per-user `py` launcher was blocked by policy → reinstalled with `Include_launcher=0`)

### Database
- [x] Neon project created (org Sasank, project `portfolio`, us-east-1, **PG 18.7**); both connection strings saved outside repo
- [x] `docker-compose.yml`: `postgres:18`, env from `.env`, port 5432, **named volume `pgdata` at `/var/lib/postgresql`** (PG 18 changed this from `/var/lib/postgresql/data`), `pg_isready` healthcheck
- [x] Verified local **PG 18.7** = Neon; verified data survives `down`/`up` (persistence test)
- [x] `.env` (ignored) + `.env.example` (committed)

### Code (TDD)
- [x] `pytest.ini` (`DJANGO_SETTINGS_MODULE = config.settings`), `tests/__init__.py`
- [x] `config/env.py`:
  - `env(name, default=None)` → `os.environ.get(name, default)`
  - `env_bool(name, default=False)` — missing → `default`; set → `strip().lower() in _TRUE_VALUES`; empty/unknown → `False`
- [x] **25 tests** in `tests/test_env.py` (parametrized true/false values incl. whitespace, empty, missing+default, empty-with-default-True bug case, `env` value/default)
- [x] `mypy.ini` (strict, django-stubs plugin, excludes `.penv` and migrations, relaxed for `tests.*`)
- [x] mypy **1.19.1** + django-stubs **5.2.9** (matched to Django 5.2); `python_version = 3.13`
- [x] Fixed strict-mode errors: `ALLOWED_HOSTS: list[str] = []`, `def main() -> None:`
- [x] `env.py` refactor: `_TRUE_VALUES = frozenset(...)`, `env_bool` returns `default` directly, docstring fixed
- [x] Checks green: 25 passed · ruff clean · mypy "no issues in 9 source files"
- [x] Atomic commits pushed (2026-12-14): `c0d5215` env helpers · `5db3596` strict mypy · `1af2a46` PROGRESS.md
- [x] Read-only access to `D:\portfolio` granted to Claude for reviews

### Step 1 — Restructure (2026-12-14, PC)
- [x] Clean, green baseline confirmed (25 passed · ruff · mypy 9 files · tree clean)
- [x] `git ls-files` audit found `db.sqlite3` **tracked** (+ `.gitignore` typo `db.sqlite`) → `git rm --cached`, fixed pattern, added `.mypy_cache/` → `4c87da2`
- [x] Renamed task file `step-01-restructured.md` → `step-01-restructure.md` → `96bea9c`
- [x] `git mv` Django files into `backend/` (13 × `renamed:`) + `.gitattributes` + `.editorconfig` → `5d83e4d`
- [x] Checks green from `backend/`: rootdir `backend`, 25 passed · ruff · mypy 9 files · `manage.py check`
- [x] `git log --follow backend/config/env.py` shows full history (`R100` on the move)
- [x] Fixed silent config typos found by checking effects → `f5b18ee` (`*.bat eol=crlf`, removed `*.svg binary`, `insert_final_newline`, no spaces in glob)
- [x] EditorConfig for VS Code extension installed
- [x] Laptop: done via Step 2 Part I (`git pull` → uv → `uv sync` → `uv run pytest`)

### Step 2 — uv (2026-12-14, PC)
- [x] Baseline green; docs committed separately first → `c4317fe`
- [x] uv **0.13.15** installed; `UV_LINK_MODE=copy` (User env var)
- [x] Removed broken Chocolatey `python`/`python3`/`python313` records + shim (admin, `-n --skip-autouninstaller`, exact targets)
- [x] `.python-version` = `3.13`; `pyproject.toml` with **4 direct deps** (`~=` ranges) + `[dependency-groups] dev`; no `[build-system]` (app, not library)
- [x] `uv lock` (25 packages; `tzdata`/`colorama` behind `win32` markers; 94 hashes) → `uv sync` → `backend\.venv` → `eb769ce`
- [x] Environment comparison (`Compare-Object` old vs new freeze): psycopg 3.3.10, ruff 0.17.7 (patches); orphan `ast_serialize` found in old `.penv`
- [x] pytest + mypy + django-stubs config → `pyproject.toml`; `pytest.ini`, `mypy.ini` deleted; proved with `configfile: pyproject.toml` + 🔴→🟢 (`toolmypy` typo) → `b7c9d39`
- [x] `requirements*.txt` removed → `6872e6b`; pushed
- [x] VS Code interpreter → `backend\.venv`; `.penv`, all old caches and `db.sqlite3` deleted
- [x] Final proof from clean caches: 25 passed · ruff clean · mypy 9 files · `manage.py check` clean
- [x] Laptop (Part I): uv installed, `git pull`, `uv sync` (Python 3.13.14), 25 passed, interpreter → `backend\.venv`, `.penv` deleted

### Step 3 — env helpers + settings + /healthz (2026-12-14/15, PC)
- [x] Working copies CRLF → `git rm --cached -r -q .` + `git reset --hard` → LF on disk
- [x] `env_list` (strip, drop blanks, missing → default, empty ignores default) → `1e47f1d`
- [x] `parse_database_url` → `DatabaseConfig` TypedDict; `urlsplit`, `unquote`, `parse_qsl`, both schemes, `ValueError` without the URL → `d985872`
- [x] `env()` `@overload` (str default → `str`) → `fa64d80`
- [x] `settings.py` reads only the environment: `SECRET_KEY`, `DEBUG` (default **False**), `ALLOWED_HOSTS`, `DATABASES` via `DATABASE_URL`; `rest_framework` added → `1a7340a`
- [x] **No `.env` loading in the app**; `python-dotenv` removed → `fa9f1e6`
- [x] Docker Postgres: volume recreated with `portfolio` password; 18 migrations `[X]`; 10 tables; no SQLite
- [x] `/healthz`: `JsonResponse`, `@require_safe` (GET/HEAD; POST → 405), zero DB queries (tested) → `ad17ac0`
- [x] `.env.example` = safe defaults → `435b583`
- [x] Final: **51 passed** · ruff · mypy **11** files · `manage.py check`
- [x] Laptop (Part J, 2026-12-15): `git pull`; only `docker-compose.yml` was CRLF (delete + `git checkout`); no `.vscode/settings.json`; a **native PostgreSQL 17 Windows service** owned `localhost:5432` → stopped + startup Manual (admin shell); volume recreated; 18 migrations; **51 passed** (Python 3.13.14)

### Step 4 — Backend in Docker (2026-12-15/16, PC)
- [x] Task file first → `8dc3ba1`; pasted whitespace fixed as a new commit (pushed commit, no force) → `0dc0e45`
- [x] `gunicorn~=27.0.1` (runtime dep, no sub-deps) → `6356ae3`
- [x] `.dockerignore`: context **147.6 MB → ~0.5 kB**; `**/` gotcha proven 🔴→🟢
- [x] Multi-stage Dockerfile (`base` · `builder` · `builder-dev` · `dev` · `runtime` last): pinned `python:3.13.18-slim-trixie` + uv `0.13.15`, `uv sync --locked` (🔴 proven on a stale lock), venv `/opt/venv`, user `app` uid 10001, root-owned read-only code (`touch` → Permission denied), exec-form gunicorn with `--no-control-socket`, `HEALTHCHECK` on `/healthz` (healthy 🟢 / unhealthy 🔴) → `3fddbf4`
- [x] Runtime serves `/healthz` with **no env and no DB**; stop exec form 0.64 s / exit 0 vs shell form whole grace period / exit 137
- [x] Images: runtime **265 MB / 57.8 MB**, dev **403 MB / 90.3 MB**; formatting-only rebuild → identical image manifests
- [x] Compose: `x-backend` anchor, `migrate` one-shot (gate proven: wrong password → exit 1), `backend` after `service_completed_successfully`, bind mount hot reload, `127.0.0.1:8000`, `${DJANGO_SECRET_KEY:?}` fail-fast proven → `93b07b8`
- [x] **51 passed on host (win32) and in the container (linux, 3.13.18, `db:5432`)**; data survived `down`/`up` (db container recreated)
- [ ] Laptop (Part J)

### Lessons from these sessions
- Read the red: `client.post("healthz")` (no `/`) failed `404 == 405`, not the predicted `200 == 405`; a red for the wrong reason proves nothing.
- Triangulate to kill overfitted greens (`item != " "`); transform before filtering.
- Linters find invisible bugs: ruff F811 (duplicate test name → shadowed test never ran), mypy `[return-value]` (`return default` copied from `env_bool`).
- Hidden config sources: an editor setting injected `.env` into every terminal. Check process → User → Machine → tool → editor.
- `POSTGRES_PASSWORD` only applies when the volume is first created.
- Tools differ on paths: uv `--env-file` drops backslashes → use forward slashes.
- "Authentication failed" can mean the **wrong server**: Docker bound IPv4 only, yet `::1` answered → a native Postgres service on 5432. Check `Get-Service *postgres*` / `netstat -ano | findstr :5432` before debugging passwords.
- Paste only commands into a terminal, never prompts or output (admin shell tried to run a whole transcript).
- Pushed commit message typo (`man()`) left as is — **fix messages before pushing, never rewrite pushed history**; check with `git log --oneline -3` before `git push`.
- After any auto-fix (`ruff check --fix`), re-run tests before committing.
- "Working tree clean" ≠ "everything tracked should be tracked" → audit with `git ls-files` before refactors.
- `.gitignore` never affects already-tracked files (that's how the `db.sqlite` typo hid).
- Config typos fail **silently** (`eol-crlf`, `inseft_final_newline`) → verify effects with `git check-attr`, like a red/green test.
- `git log --follow` is a heuristic: empty `env.py` matched empty `README.md` (`C100`), so the last line of its history is a false match. Real history starts at `4a30746`.
- One command per line in PowerShell (or separate with `;`).
- Commit only **after** the checks pass (`eb769ce` was committed first and checked afterwards).
- Silent config typo #3: `[[toolmypy.overrides]]` → valid TOML, ignored. Config precedence (`.ini` beats `pyproject.toml`) is silent too → prove with `configfile:` and a 🔴→🟢 run.
- Before a cleanup/uninstall, ask "what will this *match*?" Prefer exact targets over scope-widening flags (`--force-dependencies` pulled in `vcredist2015`).
- `pip` only adds packages, so venvs drift (orphan `ast_serialize`); `uv sync` removes extras.
- A proxy metric can improve for an unrelated reason (BuildKit incremental context sync shrank the upload before `.dockerignore` existed) → check the **effect** (`ls /app`).
- A surprising number gets investigated, not rounded: "3.4 s ≈ 10 s" was wrong; `docker events` showed a 3 s daemon default.
- New upstream defaults can clash with hardening (gunicorn control socket vs no-home user): read the log, use the documented flag, prefer disabling over widening permissions.
- `docker build --check` lints Dockerfile patterns, not tool arguments (`-gid` passed the lint, failed the build).
- Editors may write a file several times per save (4 reloads for edit + revert).

---

## 8. Now 🔨

### 8.1 Step 4 — laptop
- [ ] Part J of `docs/tasks/step-04-docker.md` on the laptop (`git pull` → PG 17 service still stopped → `docker compose up --build -d` → healthz → 51 passed in container and on host)

### 8.2 Step 4b — Vault
- [ ] Write `docs/tasks/step-04b-vault.md` first (scope in §9)

---

## 9. Next ⏭️ (in order)

### Step 4b — Vault (Community) in Compose
- [ ] Vault service in Compose (dev mode first, then file/raft storage + unseal to learn sealing)
- [ ] KV v2 secrets for `DJANGO_SECRET_KEY`, `DATABASE_URL`; policy + AppRole for the backend
- [ ] Inject into the backend's environment from outside the app (app code unchanged); `.env` no longer needed for Django

### Step 5 — CI (GitHub Actions)
- [ ] `.github/workflows/ci.yml`: checkout → install uv → `uv sync` → ruff → mypy → pytest (with Postgres 18 service) → `docker build`
- [ ] Also run the suite **in the dev image** (`docker compose run --rm backend pytest`) and smoke-test the runtime image (`/healthz`, `id` = 10001, `/app` not writable)
- [ ] Whitespace + Dockerfile lint: `git diff --check`, `docker build --check`
- [ ] Push to GHCR with **SBOM + provenance**, sign (cosign keyless or GitHub artifact attestations), scan (Trivy/Scout, fail on critical); pin base image **digest** + Renovate/Dependabot
- [ ] Badge in README

### Backlog from Step 4
- [ ] Explicit grace periods: Compose `stop_grace_period`, later `terminationGracePeriodSeconds`
- [ ] `manage.py check --deploy` on the runtime image → fix warnings at M7 (HSTS, SSL redirect, secure cookies, real `SECRET_KEY`)
- [ ] Static files under gunicorn (WhiteNoise + `collectstatic`) — M7
- [ ] Filter/sample health-probe lines in access logs — observability phase
- [ ] Trust `X-Forwarded-For` / real client IP behind proxies — M7

### Step 6 — README Quickstart
- [ ] Prerequisites: Git, Docker Desktop, uv (+ Node later)
- [ ] Clone → `docker compose up`; local dev → `uv sync` + `uv run …`

### Step 7 — Verify on laptop from scratch
- [ ] Delete local env, follow README only, everything works

---

## 10. Milestones after setup

| # | Milestone | Key concepts |
| --- | --- | --- |
| M1 | Models + admin: `Experience`, `Project` (category, visibility, tech tags, `rebuild_of` → Experience, repo/demo URLs, summary/problem/decisions/learnings), `Profile` | Relational modeling, migrations, indexes, choices (`TextChoices`), admin |
| M2 | DRF API (read-only): `/api/v1/projects/`, `/api/v1/experience/`, filters, pagination, OpenAPI schema | REST, versioning, selectors layer, N+1, OpenAPI contract-first |
| M3 | Frontend setup: Next.js + TS + Tailwind + ESLint + Vitest; types generated from OpenAPI | Rendering strategies (SSG/SSR/CSR/ISR), hydration, type-safe contracts |
| M4 | Storefront pages: home, browse (filters/search), project detail, experience, about | Components, state, routing, accessibility |
| M5 | Shared header + design tokens; export as Web Component for non-React projects | Design systems, DRY across repos, micro-frontends (lite) |
| M6 | Contact form (honeypot, rate limit), SEO (meta, Open Graph, sitemap) | Security (CSRF/CORS), SEO |
| M7 | Deploy: Vercel (frontend), Render (backend), Neon, domain + HTTPS, keep-awake ping on `/healthz` | 12-factor, environments, DNS, TLS, health checks |
| M8 | First project linked: MediaWorks rebuild using shared header | Integration across repos |
| M9 | `portfolio.yaml` manifest per project repo → storefront sync | Single source of truth, automation |

**Scope rule:** ship a minimal live version (home, project list, project page, experience) as early as possible; iterate after. **Keep applying to jobs throughout.**

### Environments and platform stack (decided 2026-12-15)
All work-stack technologies are **in**, used inside this product (not a separate 7-server replica). Real **dev / staging / prod**, like a real company.

| Environment | Where | Runs | Deployed when |
| --- | --- | --- | --- |
| **dev** | PC: Docker Compose (daily coding) + one **k3s VM** | app + Postgres + Vault | push to a feature branch |
| **staging** | Laptop VMs (Hyper-V assumed; VirtualBox if Windows Home): **kubeadm** (1 control plane ~4 GB + 3 workers ~6 GB) with **Calico**, **MetalLB**, **Longhorn**, **Argo CD**, **AWX**; **Patroni** + etcd on 3 small DB VMs (~2 GB) | full prod-like stack | merge to `main` (Argo CD pulls from Git: no inbound access needed) |
| **prod** | Public. **Assumption:** Kubernetes on VMs, deployed by Argo CD like staging; provider decided at M7 (paid once subscriptions launch; free path OK for the showcase before that) | same manifests as staging | Git tag / release |

| Technology | Job in the product | When |
| --- | --- | --- |
| Docker / Compose | dev environment | Step 4 |
| Vault (Community) | all secrets; app reads env vars via `config/env.py`; in-cluster via External Secrets Operator | Step 4b → cluster |
| GitHub Actions | lint · types · tests · build image → GHCR | Step 5 |
| Ansible + AWX | build and harden the VMs (firewalld, SELinux, chrony); AWX runs the playbooks | infra phase 1 |
| kubeadm + Calico + MetalLB | staging/prod cluster; NetworkPolicy (e.g. only backend → Postgres); LoadBalancer IPs | infra phase 1 |
| k3s | dev cluster | infra phase 1 |
| Longhorn | replicated persistent volumes (3 workers) | infra phase 2 |
| Patroni + etcd | Postgres HA with automatic failover (staging; prod TBD vs Neon) | infra phase 2 |
| Argo CD | GitOps deploys to every environment | infra phase 2 |
| Prometheus + Grafana | metrics and dashboards (Django `/metrics`, nodes, Postgres) | infra phase 3 |
| Sentry | error tracking (Django, Next.js) | M6–M7 |

**Learning platform (later milestones):** accounts + subscriptions (Stripe) · per-learner isolated sandboxes (namespace + NetworkPolicy + ResourceQuota, or virtual clusters) · scenario injection (break DNS, kill Patroni primary, fill disk, crash-loop pods — DRTL incidents as lessons) · progress tracking · strict isolation of learner workloads.

**Order rule:** app Steps 3–7 continue first; infra phases run alongside after Step 5, so every app change already has CI.

---

## 11. Hosting notes

- Render free web service sleeps after 15 min idle (≈1 min wake). Keep-awake: external ping (cron-job.org / UptimeRobot) every 10 min to `/healthz` — **liveness only, no DB**.
- Render: 750 free instance-hours/month per workspace ≈ **one** always-on service. Exceeding suspends all free services until next month → keep other experiments in another workspace.
- Neon: ping must not wake the DB (186 CU-hours if always on > 100 free).
- Render and Neon in the same region (Virginia / us-east-1).
- Project demos may sleep; show screenshots/recordings on project pages.
- Oracle Cloud Always Free VM = alternative if Render becomes limiting (capacity not guaranteed).

---

## 12. Interview talking points (collected so far)

- **Named volume vs bind mount:** Docker-managed, correct permissions, fast → for data; bind mounts → for source code you edit live.
- **Liveness vs readiness:** `/healthz` = "process alive", no dependencies; readiness checks DB etc. and removes the instance from traffic instead of restarting it.
- **Pinning versions** (Django 5.2.20, postgres:18): a base-image change (PG 18 PGDATA path) can break deploys silently.
- **LTS vs latest:** chose Django 5.2 LTS for longer support; documented the trade-off.
- **TDD lesson:** green tests ≠ correct code (empty-vs-missing env var bug); write the test that exposes it.
- **Readable over clever:** removed `str(bool)` coincidence; return the default directly.
- **Mutation-style check:** break code on purpose to prove a test can fail.
- **Debugging from logs:** "organization policy" error → installer log showed only the per-user `py` launcher was blocked → targeted fix.
- **`is None` vs `== None`:** identity can't be overridden; PEP 8.
- **Static vs runtime checking:** mypy (before running) vs Pydantic (data at runtime) vs uv (environment) — different layers.
- **Reproducibility:** lockfile + pinned Python + containers + CI on a clean machine.
- **Safe refactor:** clean + green baseline → one structural change → compare *specific signals* (25 tests, 9 mypy files, rootdir/configfile) → commit.
- **Committed a file by mistake:** `git rm --cached` + `.gitignore` + commit; if it's a secret, **rotate** it (history still has it). `.gitignore` doesn't apply to tracked files.
- **Git renames are inferred**, not stored (similarity, default 50%) → keep moves and edits in separate commits. Real example: `--follow` traced empty `env.py` into empty `README.md` (`C100`).
- **CRLF vs LF:** `/bin/sh^M: bad interpreter` in Linux containers. Diagnose with `cat -A` / `git ls-files --eol`; prevent with `.gitattributes` (storage) + `.editorconfig` (authoring) + CI check.
- **Config fails silently:** my `.gitattributes`/`.editorconfig` had typos that raised no error; `git check-attr` exposed them (red → fix → green). Test config like code. Third example: `[[toolmypy.overrides]]` in `pyproject.toml`.
- **Manifest vs lockfile:** `pyproject.toml` = what's allowed (`~=` ranges, direct deps only), `uv.lock` = exactly what's installed, for every OS (markers like `sys_platform == 'win32'`), with hashes. Same idea as `package.json`/`package-lock.json`.
- **Environment drift:** `pip install` only adds; my old venv had an orphan package (`ast_serialize`) found with a set difference of two freezes. `uv sync` makes the env equal to the lock.
- **Config precedence:** `pytest.ini`/`mypy.ini` silently beat `pyproject.toml`; proved the switch with pytest's `configfile:` line and a red → green mypy run.
- **App vs library packaging:** no `[build-system]` for a deployed app; dependency groups (PEP 735) keep dev tools out of production.
- **Scoped cleanup:** checked what a Chocolatey uninstall would *match* before running it; exact targets, no scope-widening flags.
- **Config source inversion:** app reads only env vars; the source (runner, Vault, External Secrets) is swappable without code changes. Real env beats `--env-file` (verified).
- **Hidden config source debugging:** `.vscode` `useEnvFile` injected `.env` into terminals; found by checking each layer.
- **Liveness without dependencies:** `/healthz` has a test that fails if anyone adds a DB query (guard-rail test); GET/HEAD only.
- **Typing:** `@overload` (return type depends on argument), `TypedDict` for fixed-key dicts, narrowing with `is None`.
- **Test design:** one behavior per test, triangulation, equivalence partitioning, mutation checks, red for the right reason.
- **URL parsing:** `urlsplit` + `unquote` + `parse_qsl` instead of `split()`; never put the URL (password) in an error.
- **Git history is immutable:** amend/rebase create new commits (new SHA); don't rewrite pushed history; `reset --soft/--mixed/--hard`; `revert` for shared branches; `--force-with-lease` only on own branches; `reflog` for recovery.
- **Multi-stage + layer caching:** deps before code; build tools stay in the builder; runtime gets only `/opt/venv` + code (`docker history` shows no uv). Changing a parent layer invalidates all later layers.
- **Build context:** `.dockerignore` cut 148 MB → <1 kB; anything in a layer is permanent; `.dockerignore` ≠ `.gitignore` matching.
- **Reproducible images:** pinned patch + digest, `uv sync --locked` (build fails on a stale lock), identical manifests after a comments-only change.
- **Least privilege in containers:** fixed uid 10001, root-owned code, verified with `id` + write probe; K8s `runAsNonRoot`, `readOnlyRootFilesystem`, `allowPrivilegeEscalation: false`.
- **PID 1 and signals:** exec form → graceful (0.64 s, exit 0); shell form → killed after the grace period (exit 137). Exit codes 0/1/125/128+N.
- **Dev vs prod server:** runserver vs gunicorn (pre-fork, `WEB_CONCURRENCY`, `/dev/shm` heartbeat); WSGI vs ASGI.
- **Container networking:** `0.0.0.0` inside containers; service-name DNS (`db` → 172.18.x on the project network); loopback-only publishing; NAT gateway as client IP.
- **Health checks across platforms:** Docker `HEALTHCHECK` (report only) · Compose `service_healthy` · K8s liveness/readiness/startup probes (ignore `HEALTHCHECK`); probe traffic floods access logs.
- **Migrations as a gated job:** one-shot `migrate`, app starts only on exit 0 (proven) → K8s Job / Argo CD PreSync hook.
- **Supply chain:** SBOM + SLSA provenance + signing; admission policies; deploy by digest.
- **Fail fast in config:** `${VAR:?msg}` stops Compose before anything runs.

---

## 13. Open questions

- [ ] Final domain name (check `sasankvaranasi.dev` / `.com` on Porkbun)
- [x] **Secrets manager → Vault** (matches DRTL at work; see §10 work-stack table). Prod sync method still open (M7).
- [ ] **Secrets manager notes** (raised 2026-12-15): wants HashiCorp Vault for secrets now and later. HCP Vault Secrets (free SaaS) is gone (EOL 2026-07-01). Options: Vault Community (BSL, free self-hosted) · OpenBao (MPL fork, same CLI/API) · Infisical (MIT core, free cloud ≤5 identities) · AWS SSM Parameter Store (standard params free) · SOPS (encrypted files in Git). Design rule either way: app keeps reading env vars via `env.py`; the secret store *fills* the environment. Local placement: likely Step 4b (after backend is in Docker). Prod: decide at M7.
- [x] Is the EditorConfig extension adding final newlines on save? **Yes** (hex test 2026-12-15: `hello` → `68 65 6C 6C 6F 0A`). Missing newlines came from pasted files.
- [ ] Which project gets the first live demo after MediaWorks?
