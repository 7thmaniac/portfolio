# Portfolio — Progress, Decisions & Runbook
 
> Single source of truth for this project. Read this first in every new chat or on a new machine.
> Update it at the end of every session: tick what's done, move **Now**, add decisions with a one-line *why*.
 
**Last updated:** 2026-12-14 (Step 1 done on PC; laptop pull pending; Step 2 next)
**Task files:** one per step in `docs/tasks/` (done: `step-01-restructure.md`; in progress: `step-02-uv.md`)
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
| Backend hosting | Render (web service) | free tier | Free; keep-awake ping on `/healthz` |
| Frontend hosting | Vercel | free (Hobby) | Native Next.js support; static pages never sleep |
| DB driver | psycopg 3 (`psycopg[binary]`) | 3.3.9 | Modern driver; binary wheels on Windows |
| Config | python-dotenv + own `config/env.py` | python-dotenv 1.2.4 | 12-factor config; `env.py` hand-built for learning |
| Package/env manager | uv (planned, Step 2) | — | Lockfile with hashes, installs Python itself, fast |
| Lint/format | ruff | 0.17.6 | One fast tool for lint + format + import sorting |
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
| Virtualenv | `.penv` at repo root (moves to `backend/` with uv) | `.penv` at repo root |
| Docker | Desktop 4.41.2 / Engine 28.1.1 | Desktop (same major) |
| Shell | PowerShell in VS Code | PowerShell in VS Code |
 
### Activate the environment (every new terminal)
```powershell
cd D:\portfolio                       # E:\portfolio on laptop
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.penv\Scripts\Activate.ps1          # prompt must show (.penv)
```
 
### Local `.env` (never committed; template is `.env.example`)
```
DJANGO_SECRET_KEY=dev-only-change-me
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
POSTGRES_USER=portfolio
POSTGRES_PASSWORD=portfolio            # each machine's local DB can differ
POSTGRES_DB=portfolio
DATABASE_URL=postgres://portfolio:portfolio@localhost:5432/portfolio
```
 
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
 
### Current (after Step 1, commit `f5b18ee`)
```
portfolio/
├── backend/
│   ├── config/        (__init__, asgi, env.py, settings, urls, wsgi)
│   ├── tests/         (__init__.py, test_env.py)
│   ├── manage.py
│   ├── pytest.ini · mypy.ini
│   └── requirements.txt · requirements-dev.txt
├── docs/              (PROGRESS.md, tasks/step-01-restructure.md)
├── docker-compose.yml
├── .gitattributes · .editorconfig · .gitignore
├── .env.example · README.md (empty)
├── .github/modernize/ (VS Code extension runtime files; self-ignored, not ours)
└── .penv/ · .env · db.sqlite3 · old root caches   (ignored)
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
- **All checks pass before every commit:** `pytest` · `ruff check .` · `mypy .`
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
- `pip freeze` → use `pip freeze | Out-File -Encoding ascii requirements.txt` (until uv replaces it).
- psql output stuck in a pager → press `q`; or add `-P pager=off`.
- `--mount type=bind` needs the host folder to exist; `-v` creates it.
 
**Git**
- Commit: code, `pyproject.toml`/requirements, `pytest.ini`, `mypy.ini`, `ruff.toml`, `.gitignore`, `.env.example`, `docs/`.
- Ignore: `.penv/`, `.venv/`, `.env`, `__pycache__/`, `.pytest_cache/`, `.ruff_cache/`, `.mypy_cache/`, `.vscode/`, `db.sqlite3`.
- Move files with `git mv` so history follows (`git log --follow <file>`). Keep moves and edits in **separate commits** (rename detection is similarity-based).
- **Where to run what:** Django tools (`pytest`, `ruff`, `mypy`, `manage.py`) from `backend/`; Git and Docker Compose from the root.
- Test config, don't eyeball it: `git check-attr text eol -- <file>`, `git check-ignore -v <file>`, `git ls-files --eol <file>`.
- `git log -4` (with dash) limits count; `git log 4` means revision "4". Press `q` to leave the pager.
 
---
 
## 6. Command cheat-sheet
 
```powershell
# checks (run from backend/)
pytest                 # all tests
pytest -v              # one line per test
ruff check .           # lint
ruff check --fix .     # auto-fix lint (e.g. import order)
ruff format .          # format code
mypy .                 # type check
python manage.py check # Django system checks
 
# database (from repo root)
docker compose up -d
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
- [x] Laptop: `git pull` → `cd backend` → `pytest` (Part H)
 
### Lessons from these sessions
- Pushed commit message typo (`man()`) left as is — **fix messages before pushing, never rewrite pushed history**; check with `git log --oneline -3` before `git push`.
- After any auto-fix (`ruff check --fix`), re-run tests before committing.
- "Working tree clean" ≠ "everything tracked should be tracked" → audit with `git ls-files` before refactors.
- `.gitignore` never affects already-tracked files (that's how the `db.sqlite` typo hid).
- Config typos fail **silently** (`eol-crlf`, `inseft_final_newline`) → verify effects with `git check-attr`, like a red/green test.
- `git log --follow` is a heuristic: empty `env.py` matched empty `README.md` (`C100`), so the last line of its history is a false match. Real history starts at `4a30746`.
- One command per line in PowerShell (or separate with `;`); VS Code auto-activates `.penv`.
 
---
 
## 8. Now 🔨
 
> Leftover from Step 1: **laptop** `git pull` → activate `.penv` → `cd backend` → `pytest` (25 passed). Do it the next time you use the laptop.
 
### 8.1 Step 2 — uv (reproducible Python environment)
- [ ] Install uv (PC + laptop)
- [ ] `backend/.python-version` → `3.13`
- [ ] `backend/pyproject.toml`: project metadata, runtime deps, `[dependency-groups] dev = [...]`
- [ ] Move pytest, ruff, mypy config into `pyproject.toml`; delete `pytest.ini`, `mypy.ini`, `ruff.toml`
- [ ] `uv lock` → commit `uv.lock`
- [ ] `uv sync` → venv at `backend/.venv`; delete old `.penv`
- [ ] `uv run pytest` · `uv run ruff check .` · `uv run mypy .`
- [ ] Remove `requirements*.txt` once everything passes
- [ ] Laptop: install uv → `git pull` → `uv sync` → `uv run pytest`
- [ ] Delete old root caches (`.mypy_cache`, `.pytest_cache`, `.ruff_cache`) and `.penv` once `backend/.venv` works
 
---
 
## 9. Next ⏭️ (in order)
 
### Step 3 — Finish `config/env.py` (TDD) and wire settings
- [ ] `env_list(name, default="")` — split on commas, strip, drop empties
- [ ] `parse_database_url(url)` — `postgres`/`postgresql` only (else `ValueError`); ENGINE, NAME, USER, PASSWORD (`unquote`), HOST, PORT (`""` if absent), OPTIONS from **all** query params
- [ ] Tests: local URL, encoded password (`%40`→`@`), Neon URL with `sslmode` + `channel_binding`, missing port, non-postgres rejected
- [ ] `settings.py`: `load_dotenv(BASE_DIR.parent / ".env")`; `SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `DATABASES` via helpers; add `rest_framework`
- [ ] Safe local defaults so the app runs without `.env`
- [ ] `python manage.py migrate` against Docker Postgres
- [ ] `/healthz` view (liveness, **zero DB queries**) + test with `CaptureQueriesContext`
 
### Step 4 — Backend in Docker
- [ ] `backend/Dockerfile`: multi-stage, uv, non-root user, `.dockerignore` (incl. `.venv`, `.penv`)
- [ ] Compose `backend` service: depends on `db` healthy, runs migrations, hot reload via bind mount of source code
- [ ] `docker compose up` → `http://localhost:8000/healthz` → `{"status": "ok"}`
 
### Step 5 — CI (GitHub Actions)
- [ ] `.github/workflows/ci.yml`: checkout → install uv → `uv sync` → ruff → mypy → pytest (with Postgres 18 service) → `docker build`
- [ ] Badge in README
 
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
- **Config fails silently:** my `.gitattributes`/`.editorconfig` had typos that raised no error; `git check-attr` exposed them (red → fix → green). Test config like code.
 
---
 
## 13. Open questions
 
- [ ] Final domain name (check `sasankvaranasi.dev` / `.com` on Porkbun)
- [ ] Laptop: confirm Python 3.13.x and rebuild venv after uv migration
- [ ] Which project gets the first live demo after MediaWorks?
 