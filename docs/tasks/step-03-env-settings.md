# Step 3 — Finish `config/env.py` (TDD) and wire settings
 
> Task file for one step. The big picture lives in `docs/PROGRESS.md`.
> Status: **Done (PC + laptop)** · Started: 2026-12-14 · Finished: 2026-12-15
> Commits: `4afb1c3` task file · `1e47f1d` env_list · `d985872` parse_database_url · `fa64d80` env() overloads · `1a7340a` settings from env + Postgres + DRF · `fa9f1e6` remove python-dotenv · `ad17ac0` /healthz · `435b583` .env.example
> Final signals: **51 passed** · ruff clean · mypy **11** files · `manage.py check` clean · 18 migrations `[X]` · 10 tables
 
---
 
## 1. Goal
 
Make `settings.py` read everything that changes between machines (secret key, debug, hosts, database) from **environment variables**, through small tested helpers in `config/env.py`. Then:
 
- the app talks to **Postgres 18 in Docker** (not SQLite), and `migrate` runs against it
- the app still runs with **no `.env` at all** (safe local defaults)
- there is a `/healthz` endpoint that proves the process is alive and **never touches the database**
 
## 2. Why
 
- **12-factor config:** the same code runs on your PC, the laptop, CI, Docker and Render. Only the environment changes. Secrets never live in Git.
- **Hand-built helpers (for learning):** real projects often use `django-environ` or `dj-database-url`. Building `env_list` and `parse_database_url` yourself teaches URL parsing, percent-encoding and type narrowing, and gives you good interview stories. They're small and fully tested, so the cost is low.
- **`DATABASE_URL`:** Neon, Render and most hosts give you **one URL**. Turning it into Django's `DATABASES` dict in one tested function keeps `settings.py` simple and the same in every environment.
- **`/healthz` without DB:** Render's keep-awake ping hits it every 10 minutes. If it touched Neon, the database would never scale to zero, and you'd blow through the 100 free CU-hours (see PROGRESS §11).
 
## 3. Starting state (checked 2026-12-14, read-only)
 
- `config/env.py`: `env(name, default=None) -> str | None`, `env_bool(name, default=False)`, `_TRUE_VALUES` frozenset
- `tests/test_env.py`: **25 tests** (parametrized true/false values, missing/default, empty-with-default-True, `env` value/default)
- `settings.py`: still the `startproject` version: hard-coded `django-insecure-…` key, `DEBUG = True`, `ALLOWED_HOSTS: list[str] = []`, **SQLite**, no `rest_framework`
- `urls.py`: only `admin/`
- `.env.example`: `DJANGO_DEBUG=True`, `change-me` passwords, **no final newline**
- **Working copies are CRLF** (`^M` at every line end in `env.py`, `settings.py`, tests, `.env.example`, `docker-compose.yml`), even though `.gitattributes` says `eol=lf`. Git *stores* LF (fine), but the files on disk were checked out before `.gitattributes` existed and were never refreshed. `pyproject.toml` is LF (created after). Fixed in Part B.
- `docker-compose.yml` has one line with trailing spaces (under `POSTGRES_DB`). Harmless; EditorConfig trims it next time you save the file.
 
## 4. What we'll build
 
| Piece | Where | Tests |
| --- | --- | --- |
| `env_list(name, default="") -> list[str]` | `config/env.py` | 13 (C3b parametrized ×8) |
| `parse_database_url(url) -> DatabaseConfig` | `config/env.py` | 10 (5 + 2 parametrized + 3 parametrized) |
| `env()` typed with `@overload` | `config/env.py` | mypy is the test |
| Settings from env + DRF | `config/settings.py` | `manage.py check`, `shell -c`, `migrate` |
| `/healthz` | `config/views.py`, `config/urls.py` | 3 in `tests/test_healthz.py` |
 
**Expected signals at the end:** **51 passed** · ruff clean · mypy **11** source files · `manage.py check` clean · `showmigrations` all `[X]`.
 
**Decisions (made here, explained in Parts C–G):**
- Empty value ≠ missing (same rule as `env_bool`): `DJANGO_ALLOWED_HOSTS=` gives `[]`, not the default. Missing gives the default.
- `DEBUG` defaults to **False** (*secure by default*): forgetting the variable in production never shows debug pages. Your local `.env` sets it to `true`.
- `parse_database_url` errors **never include the URL**, because it contains the password and error messages end up in logs.
- `/healthz` uses plain Django (`JsonResponse`), not DRF. It has no auth, no content negotiation and nothing that could touch the DB. It allows GET **and HEAD** (`@require_safe`), because uptime pingers often send HEAD.
 
## 5. Steps
 
### Part A — Clean, green state
```powershell
cd D:\portfolio
git pull
git status
cd backend
uv sync
uv run pytest
uv run ruff check .
uv run mypy .
```
- [ ] `git pull` → "Already up to date."
- [ ] `git status` → working tree clean
- [ ] `uv sync` → "Audited N packages" (nothing installed or removed)
- [ ] **25 passed** · All checks passed! · no issues in **9** source files
 
### Part B — Fix line endings in the working copy (no commit)
From the repo root, with a **clean** tree (Part A):
```powershell
cd D:\portfolio
git ls-files --eol backend/config/env.py
```
- [ ] Shows `i/lf  w/crlf  attr/text=auto eol=lf`. **i** = index (what Git stores), **w** = working copy (your disk).
 
Re-check out every file so `.gitattributes` is applied on disk:
```powershell
git rm --cached -r -q .
git reset --hard
git ls-files --eol backend/config/env.py
git status
```
- [ ] Now `i/lf  w/lf`
- [ ] `git status` → clean (nothing changed in Git, only on disk)
- [ ] `.env`, `.venv`, `.vscode` are untouched (ignored files aren't affected)
 
Why this is safe: `git rm --cached` only empties the **index**. `git reset --hard` rebuilds the index from `HEAD` and rewrites the tracked files on disk using the current `.gitattributes`. It's only safe **because the tree was clean**. With uncommitted edits, `reset --hard` would throw them away.
 
VS Code: the status bar (bottom right) now shows **LF** for these files.
 
### Part C — `env_list` (TDD, one test at a time)
Open `backend/tests/test_env.py`. Change the import line to `from config.env import env, env_bool, env_list`.
 
**C1 — splits on commas**
```python
def test_env_list_splits_on_commas(monkeypatch):
    monkeypatch.setenv("ITEMS", "a,b")
    assert env_list("ITEMS") == ["a", "b"]
```
`uv run pytest` → 🔴 **ImportError** (`cannot import name 'env_list'`). An import error is a valid red: the test can't even run. Note that the whole file fails to collect, so the error appears **once**, not as 25 failures.
 
Least code to go green, in `config/env.py` (below `env_bool`):
```python
def env_list(name: str, default: str = "") -> list[str]:
    value = env(name)
    if value is None:
        value = default
    return value.split(",")
```
→ 🟢 26 passed. Run `uv run mypy .` too.
 
Why is the `None` branch already here? Not for the test. **mypy** needs it: `env()` returns `str | None`, and `None` has no `.split`. The `if value is None` check *narrows* the type to `str`. The type checker is forcing you to handle "missing".
 
**C2 — missing, no default → empty list**
```python
def test_env_list_missing_without_default_is_empty(monkeypatch):
    monkeypatch.delenv("ITEMS", raising=False)
    assert env_list("ITEMS") == []
```
→ 🔴 `assert [''] == []`. **Gotcha:** `"".split(",")` is `[""]`, a list with one empty string, not `[]`. Without this, `ALLOWED_HOSTS` would be `[""]`.
 
🟢 Replace the last line:
```python
    return [item for item in value.split(",") if item]
```
 
**C3a — strips whitespace around items** (one behavior per test; the first draft "strips **and** drops" had two)
```python
def test_env_list_strips_whitespace_around_items(monkeypatch):
    monkeypatch.setenv("ITEMS", " a , b ")
    assert env_list("ITEMS") == ["a", "b"]
```
→ 🔴 `[' a ', ' b '] == ['a', 'b']`. 🟢 `return [item.strip() for item in value.split(",") if item]` → 28.
Spaces *inside* an item stay (`"New York"`); `.strip()` only trims the ends.
 
**C3b — drops whitespace-only items**
```python
def test_env_list_drops_blank_items(monkeypatch):
    monkeypatch.setenv("ITEMS", "a, ,b")
    assert env_list("ITEMS") == ["a", "b"]
```
→ 🔴 `['a', '', 'b']`: the filter checks the **raw** `" "` (truthy), then it's stripped to `""`.
 
**Overfitting trap (happened 2026-12-15):** first green was `if item and item != " "`. It passes, but only for exactly one space. **Triangulate** with `pytest.param(value, expected, id=...)`, one representative per equivalence class: `one-space`, `many-spaces`, `tab`, `trailing-blank`, `blanks-everywhere`, `only-whitespace` (→ `[]`), `leading-blank-item`, `trailing-blank-item` → 🔴 8 failed.
**Order bug:** `[item.strip() for item in items if item]` filters the **raw** item, then strips. Transform first, then filter → 🟢 36 (the refactor below *is* the fix).
 
🔵 **Refactor (DRY):** strip once, then filter:
```python
    items = (item.strip() for item in value.split(","))
    return [item for item in items if item]
```
→ still 🟢. (The round brackets make a *generator*. It's lazy, so no throwaway list.)
 
**C4 — uses the default when missing**
```python
def test_env_list_uses_default_when_missing(monkeypatch):
    monkeypatch.delenv("ITEMS", raising=False)
    assert env_list("ITEMS", default="x, y") == ["x", "y"]
```
→ 🟢 immediately. **Prove it can fail:** change `value = default` to `value = ""` → 🔴 → change it back → 🟢.
 
**C5 — empty value ignores the default**
```python
def test_env_list_empty_value_ignores_default(monkeypatch):
    monkeypatch.setenv("ITEMS", "")
    assert env_list("ITEMS", default="x") == []
```
→ 🟢 immediately. This test **documents a decision**: set-but-empty means "I explicitly want nothing", same as `env_bool`. **Prove it:** change `if value is None:` to `if not value:` → 🔴 → change it back → 🟢.
 
Checks and commit:
```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy .
git add config/env.py tests/test_env.py
git commit -m "Add env_list helper"
```
- [ ] **38 passed** · ruff clean · mypy 9 files · committed
 
### Part D — `parse_database_url` (TDD)
Same test file. Import: `from config.env import env, env_bool, env_list, parse_database_url`, and add `import pytest` if it isn't at the top already (it is).
 
**Test data rule:** use **different** values for user, password and database name (`alice`, `s3cret`, `shop`). If they were all `portfolio`, swapping two fields in the code would still pass. **Never put your real Neon URL in a test.** Tests are committed.
 
**D1 — local URL, full result**
```python
def test_parse_database_url_local():
    assert parse_database_url("postgres://alice:s3cret@localhost:5432/shop") == {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "shop",
        "USER": "alice",
        "PASSWORD": "s3cret",
        "HOST": "localhost",
        "PORT": "5432",
        "OPTIONS": {},
    }
```
→ 🔴 ImportError.
 
🟢 In `config/env.py`, update the imports at the top (stdlib group, alphabetical):
```python
import os
from typing import TypedDict
from urllib.parse import urlsplit
```
Then add, after `_TRUE_VALUES`:
```python
class DatabaseConfig(TypedDict):
    ENGINE: str
    NAME: str
    USER: str
    PASSWORD: str
    HOST: str
    PORT: str
    OPTIONS: dict[str, str]
```
And at the bottom:
```python
def parse_database_url(url: str) -> DatabaseConfig:
    parts = urlsplit(url)
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": parts.path.removeprefix("/"),
        "USER": parts.username or "",
        "PASSWORD": parts.password or "",
        "HOST": parts.hostname or "",
        "PORT": str(parts.port),
        "OPTIONS": {},
    }
```
→ 🟢 39. `uv run mypy .` → clean.
 
Why `TypedDict`: a plain `dict[str, Any]` lets a typo like `"PASWORD"` slip through. A `TypedDict` makes mypy check every key and value type. Why `or ""`: `urlsplit` returns `None` for missing parts, and Django wants strings.
 
**D2 — percent-encoded password**
```python
def test_parse_database_url_unquotes_password():
    url = "postgres://alice:p%40ss%3Aword@localhost:5432/shop"
    assert parse_database_url(url)["PASSWORD"] == "p@ss:word"
```
→ 🔴 (`'p%40ss%3Aword'`). In a URL, `@` and `:` are delimiters, so a password containing them **must** be encoded (`%40`, `%3A`). We must decode it.
 
🟢 `from urllib.parse import unquote, urlsplit` and `"PASSWORD": unquote(parts.password or ""),`
 
**D3 — query parameters become OPTIONS (Neon style)**
```python
def test_parse_database_url_query_params_become_options():
    url = (
        "postgresql://neondb_owner:fakepass@ep-example-123456-pooler.us-east-1.aws.neon.tech/neondb"
        "?sslmode=require&channel_binding=require"
    )
    assert parse_database_url(url)["OPTIONS"] == {
        "sslmode": "require",
        "channel_binding": "require",
    }
```
→ 🔴 (`{}`).
 
🟢 `from urllib.parse import parse_qsl, unquote, urlsplit` and `"OPTIONS": dict(parse_qsl(parts.query)),`
 
Why **all** params: psycopg passes every OPTIONS key to libpq as a connection parameter, so new ones (e.g. `connect_timeout`) work without code changes.
 
**D3b — option values are percent-decoded** (added 2026-12-15 after a hand-written `split("&")`/`split("=")` passed D3)
```python
def test_parse_database_url_decodes_option_values():
    url = "postgresql://alice:s3cret@localhost:5432/shop?options=endpoint%3Dep-example-123456"
    assert parse_database_url(url)["OPTIONS"] == {
        "options": "endpoint=ep-example-123456"
    }
```
→ 🔴 not decoded → 🟢 `dict(parse_qsl(parsed.query))` (splits on the first `=` only, decodes `%XX`/`+`). Neon documents `options=endpoint%3D…` for old clients.
Note: the guard was widened to `_POSTGRES_SCHEMES` during D3, so D5/D6 pass immediately → prove each by breaking the guard.
 
**D4 — missing port**
```python
def test_parse_database_url_missing_port_is_empty_string():
    url = "postgres://alice:s3cret@localhost/shop"
    assert parse_database_url(url)["PORT"] == ""
```
→ 🔴 `'None' == ''`. `str(None)` is the string `"None"`. psycopg would try to connect to port "None".
 
🟢 `"PORT": str(parts.port) if parts.port is not None else "",` (an empty port makes libpq use its default, 5432).
 
**D5 — both schemes accepted**
```python
@pytest.mark.parametrize("scheme", ["postgres", "postgresql"])
def test_parse_database_url_accepts_postgres_schemes(scheme):
    url = f"{scheme}://alice:s3cret@localhost:5432/shop"
    assert parse_database_url(url)["ENGINE"] == "django.db.backends.postgresql"
```
→ 🟢 immediately (2 tests). Right now it passes because **nothing** is checked. Keep it: after D6 adds a check, this test proves the check didn't block valid schemes. (Heroku/Render use `postgres://`, Neon uses `postgresql://`.)
 
**D6 — reject anything else, without leaking the password**
```python
@pytest.mark.parametrize(
    "url",
    [
        "mysql://alice:s3cret@localhost:3306/shop",
        "sqlite:///db.sqlite3",
        "https://alice:s3cret@example.com/shop",
    ],
)
def test_parse_database_url_rejects_other_schemes(url):
    with pytest.raises(ValueError, match="scheme") as excinfo:
        parse_database_url(url)
    assert "s3cret" not in str(excinfo.value)
```
→ 🔴 `DID NOT RAISE` (3 failures).
 
🟢 Add next to `_TRUE_VALUES`:
```python
_POSTGRES_SCHEMES = frozenset({"postgres", "postgresql"})
```
and as the second line of `parse_database_url`:
```python
    if parts.scheme not in _POSTGRES_SCHEMES:
        raise ValueError(f"Unsupported database URL scheme: {parts.scheme!r}")
```
→ 🟢 **48 passed**. D5 still green.
 
**Prove the leak check works:** temporarily change the message to `f"Unsupported database URL: {url}"` → 🔴 (the `match="scheme"` still passes, but `"s3cret" in …` fails) → change it back → 🟢.
 
🔵 Refactor check: add a one-line docstring to `parse_database_url` (what it accepts, what it raises). Note that `!r` shows the value in quotes, so an empty scheme appears as `''` instead of disappearing.
 
Checks and commit:
```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy .
git add config/env.py tests/test_env.py
git commit -m "Add parse_database_url helper"
```
- [ ] **48 passed** · ruff clean · mypy 9 files · committed
 
### Part E — Wire `settings.py` (mypy drives one refactor)
 
> **Change (2026-12-15): no `.env` loading inside the app.** Settings read only the process environment via `config/env.py`. Something *outside* the app fills it: nothing (safe defaults) or `uv run --env-file ..\.env …` now; Vault from Step 4b; Vault + External Secrets in every cluster (dev = staging = prod). So: no `load_dotenv` in `settings.py`, and `uv remove python-dotenv` (own commit). Docker Compose still reads the root `.env` *itself* for `POSTGRES_*`; that's Compose, not Django.
>
> New E4 experiments: (1) no env at all → `False ['localhost', '127.0.0.1']`; (2) `$env:DJANGO_DEBUG = "true"` → `True`, then `Remove-Item Env:DJANGO_DEBUG`; (3) `uv run --env-file ..\.env python manage.py shell -c "…"` → values from the file, injected by the runner.
 
**E1 — Edit `config/settings.py`.** Replace everything from `from pathlib import Path` down to (and including) `ALLOWED_HOSTS: list[str] = []` with:
```python
from pathlib import Path

from config.env import env, env_bool, env_list, parse_database_url

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


SECRET_KEY = env(
    "DJANGO_SECRET_KEY", default="django-insecure-dev-only-not-for-production"
)
DEBUG = env_bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", default="localhost,127.0.0.1")
```
Add `"rest_framework",` as the **last** item in `INSTALLED_APPS` (Django apps first, then third-party, later your own).
 
Replace the whole `DATABASES = {…}` block with:
```python
DATABASES = {
    "default": parse_database_url(
        env(
            "DATABASE_URL",
            default="postgres://portfolio:portfolio@localhost:5432/portfolio",
        )
    ),
}
```
Why no module-level `_DEFAULT_…` constant here: Django treats **every UPPERCASE name** in settings as a setting (`"_X".isupper()` is `True`), so it would show up in `settings`. Inline defaults are fine here.
 
Why the old hard-coded key isn't a problem: it's in Git history, but it was never used anywhere real. The production key will be generated at deploy time (M7) and only live in Render's environment.
 
**E2 — Run the checks.**
```powershell
uv run pytest
uv run mypy .
```
- [ ] pytest: 48 passed (no test reads settings yet)
- [ ] mypy 🔴: `Argument 1 to "parse_database_url" has incompatible type "str | None"; expected "str"  [arg-type]`
 
mypy is right, but only half right. `env()` is declared as `-> str | None` for **every** call, even though *you* know it can't return `None` when the default is a string. Tell mypy that with **overloads**: two signatures for the type checker, one real implementation.
 
**E3 — 🟢 Overload `env()`** in `config/env.py`. Add `overload` to the import (`from typing import TypedDict, overload`) and replace `env` with:
```python
@overload
def env(name: str, default: str) -> str: ...
@overload
def env(name: str, default: None = None) -> str | None: ...
def env(name: str, default: str | None = None) -> str | None:
    value = os.getenv(name)
    if value is None:
        return default
    return value
```
`uv run ruff format .` will add blank lines between them; let it. Then:
```powershell
uv run mypy .
uv run pytest
```
- [ ] mypy 🟢 (9 files) · 48 passed
 
The first two `def`s only exist for mypy (the `...` body never runs). The third one is the real function. Now `env("X", default="y")` is typed `str`, and `env("X")` is still `str | None`.
 
**E4 — Prove settings read the environment.** Make sure your `D:\portfolio\.env` has `DJANGO_DEBUG=true` and a `DATABASE_URL` that matches your local `POSTGRES_PASSWORD`.
```powershell
uv run python manage.py check
uv run python manage.py shell -c "from django.conf import settings; print(settings.DEBUG, settings.ALLOWED_HOSTS, settings.DATABASES['default']['HOST'])"
```
- [ ] `System check identified no issues (0 silenced).`
- [ ] `True ['localhost', '127.0.0.1'] localhost`
 
(We print `HOST`, not the whole dict: **never print a password to the terminal** — terminals get screenshotted and logged.)
 
**Precedence (real env beats `.env`):**
```powershell
$env:DJANGO_DEBUG = "false"
uv run python manage.py shell -c "from django.conf import settings; print(settings.DEBUG)"
Remove-Item Env:DJANGO_DEBUG
uv run python manage.py shell -c "from django.conf import settings; print(settings.DEBUG)"
```
- [ ] `False`, then `True`
 
**Runs with no `.env` (safe defaults):**
```powershell
Rename-Item ..\.env .env.bak
uv run python manage.py check
uv run python manage.py shell -c "from django.conf import settings; print(settings.DEBUG, settings.ALLOWED_HOSTS)"
Rename-Item ..\.env.bak .env
```
- [ ] `check` clean · `False ['localhost', '127.0.0.1']`
- [ ] `.env` is back (`Test-Path ..\.env` → `True`)
 
**E5 — Checks and commits (two commits: type change, then settings):**
```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy .
git add config/env.py
git commit -m "Type env() with overloads so a str default returns str"
git add config/settings.py
git commit -m "Read settings from environment; use Postgres via DATABASE_URL; add DRF"
```
- [ ] 48 passed · clean · 9 files · 2 commits
 
### Part F — Migrate against Docker Postgres
```powershell
cd D:\portfolio
docker compose up -d
docker compose ps
```
- [ ] `db` shows `(healthy)` (repeat `ps` until it does)
```powershell
cd backend
uv run python manage.py migrate
uv run python manage.py showmigrations
```
- [ ] `Applying contenttypes.0001_initial... OK` … `Applying sessions.0001_initial... OK`
- [ ] `showmigrations`: every line `[X]` (admin, auth, contenttypes, sessions)
```powershell
cd ..
docker compose exec db psql -U portfolio -d portfolio -P pager=off -c "\dt"
```
- [ ] **10 tables**: `auth_group`, `auth_group_permissions`, `auth_permission`, `auth_user`, `auth_user_groups`, `auth_user_user_permissions`, `django_admin_log`, `django_content_type`, `django_migrations`, `django_session`
- [ ] No `db.sqlite3` reappeared: `Test-Path backend\db.sqlite3` → `False`
 
**If `password authentication failed for user "portfolio"`:** `POSTGRES_PASSWORD` only applies the **first time** the volume is created. If you changed `.env` later, the DB still has the old password. Either put the old password back in `DATABASE_URL`, or (local data only!) `docker compose down -v` → `docker compose up -d` → `migrate` again.
**If `connection refused` on 5432:** Docker isn't running, or a Windows Postgres service is already using port 5432 (`Get-Service *postgres*`).
 
### Part G — `/healthz` (TDD)
Postgres must be running (test 2 creates a temporary `test_portfolio` database).
 
`cd D:\portfolio\backend` → `New-Item tests\test_healthz.py -ItemType File` → `code tests\test_healthz.py`
 
**G1 — returns ok**
```python
import pytest
 
 
def test_healthz_returns_ok(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```
`client` is a pytest-django fixture (Django's test client: fake HTTP requests, no server). We test the **literal URL**, not `reverse("healthz")`, because the URL is the contract: the external pinger calls `/healthz` exactly.
 
`uv run pytest tests/test_healthz.py` → 🔴 `404 == 200`.
 
🟢 `New-Item config\views.py -ItemType File`:
```python
from django.http import HttpRequest, JsonResponse
 
 
def healthz(request: HttpRequest) -> JsonResponse:
    """Liveness: the process is up. Must not touch the database or other services."""
    return JsonResponse({"status": "ok"})
```
`config/urls.py`:
```python
from django.contrib import admin
from django.urls import path
 
from config import views
 
urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", views.healthz, name="healthz"),
]
```
No trailing slash on purpose: with `"healthz/"`, a request to `/healthz` gets a **301 redirect** (`APPEND_SLASH`), and some pingers treat a redirect as down.
→ 🟢
 
**G2 — zero database queries**
```python
@pytest.mark.django_db
def test_healthz_makes_no_database_queries(client, django_assert_num_queries):
    with django_assert_num_queries(0):
        client.get("/healthz")
```
→ 🟢 immediately (first run is slower while it creates `test_portfolio` and runs migrations). `django_assert_num_queries` is pytest-django's wrapper around Django's `CaptureQueriesContext`: it records every SQL query inside the `with` block.
 
**Prove it can fail:** in `healthz`, temporarily add `from django.contrib.auth.models import User` at the top of the function and `User.objects.exists()` before `return` → 🔴 `Expected to perform 0 queries but 1 was done` (it prints the SQL) → remove both lines → 🟢.
 
(Side note: without `@pytest.mark.django_db`, pytest-django **blocks** all DB access and raises `RuntimeError: Database access not allowed`. That's another way to guarantee "no DB", but it's implicit. The explicit count reads better in a review.)
 
**G3 — only safe methods**
```python
def test_healthz_rejects_post(client):
    response = client.post("/healthz")
    assert response.status_code == 405
```
→ 🔴 `200 == 405`.
 
🟢 In `views.py`: `from django.views.decorators.http import require_safe` and put `@require_safe` on the line above `def healthz`. `require_safe` allows **GET and HEAD** (UptimeRobot sends HEAD by default) and answers everything else with **405 Method Not Allowed**.
→ 🟢
 
Checks and commit:
```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy .
uv run python manage.py check
git add config/views.py config/urls.py tests/test_healthz.py
git commit -m "Add /healthz liveness endpoint (no DB, GET/HEAD only)"
```
- [ ] **51 passed** · ruff clean · mypy **11** files · check clean · committed
 
**By hand (optional):** `uv run python manage.py runserver` → open http://127.0.0.1:8000/healthz → `{"status": "ok"}` → Ctrl + C.
 
### Part H — `.env.example` matches the defaults
So that `Copy-Item .env.example .env` just works for anyone cloning (Step 6), make the example match the safe local defaults. Local Postgres passwords aren't secrets; real secrets never go in this file.
 
`code ..\.env.example` (from `backend/`) → make it exactly:
```
DJANGO_SECRET_KEY=dev-only-change-me
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
 
POSTGRES_USER=portfolio
POSTGRES_PASSWORD=portfolio
POSTGRES_DB=portfolio
 
DATABASE_URL=postgres://portfolio:portfolio@localhost:5432/portfolio
```
Save. EditorConfig adds the final newline.
```powershell
cd D:\portfolio
git diff .env.example
git add .env.example
git commit -m "Align .env.example with local defaults"
git log --oneline -7      # check every message BEFORE pushing
git push
```
- [ ] Pushed; `git status` clean
 
### Part I — Tell Claude "check", then docs
- [ ] Claude reads `D:\portfolio` (read-only): `env.py`, tests, `settings.py`, `views.py`, `urls.py`, `.env.example`, LF endings
- [ ] Copy this file to `docs/tasks/step-03-env-settings.md` in the repo; update `docs/PROGRESS.md` (tick Step 3, **Now** = Step 4, §7 done list, §12 talking points)
- [ ] `git commit -m "Docs: Step 3 (env + settings) done"` → `git push`
 
### Part J — Laptop (next time you use it)
- [ ] `cd E:\portfolio` → `git status` clean → `git pull`
- [ ] Part B there too (`git ls-files --eol …` → if `w/crlf`: `git rm --cached -r -q .` → `git reset --hard`)
- [ ] `.env` on the laptop: add/check `DATABASE_URL` matches that machine's `POSTGRES_PASSWORD`
- [ ] `docker compose up -d` → `cd backend` → `uv sync` → `uv run python manage.py migrate` → `uv run pytest` → **51 passed**
 
## 6. Done when
 
- `env.py` has `env` (overloaded), `env_bool`, `env_list`, `parse_database_url`, `DatabaseConfig`
- `settings.py` has no hard-coded secrets; Postgres via `DATABASE_URL`; `rest_framework` installed; runs without `.env`
- `migrate` applied on local Docker Postgres 18
- `/healthz` returns `{"status": "ok"}` with zero queries; POST → 405
- 51 passed · ruff clean · mypy 11 files · 6 small commits pushed · `PROGRESS.md` updated
 
## 7. New working rules after this step
 
- **Postgres must be up for the full test suite** (`docker compose up -d` from the root). Tests marked `django_db` use a throwaway `test_portfolio` database. Your real data is never touched.
- New setting that differs per machine → read it with an `env*` helper, add a safe default, add it to `.env.example`.
- **Never print `settings.DATABASES` or secrets** in a terminal, log or error message.
- Faster DB tests later (when there are many): `uv run pytest --reuse-db`.
 
## 8. What this step teaches (interview angle)
 
- **12-factor config + Dependency Inversion:** the app reads only the process environment; it never knows the source (runner `--env-file` now, Vault later, External Secrets in clusters). Real env vars beat `--env-file` (proven by experiment).
- **Hidden config sources:** `.vscode/settings.json` had `python.terminal.useEnvFile: true`, injecting `.env` into every terminal. Found by checking process → User → Machine → tool (uv) → editor.
- **Red for the right reason:** a missing `/` in `client.post("healthz")` gave `404 == 405` instead of the predicted `200 == 405`. Read the red before fixing.
- **`$` in secrets:** Compose interpolates `$name` in `.env` and silently blanks it (`WARN … "rqie_c_" variable is not set`). Quote, escape `$$`, or avoid `$`.
- **Secure by default:** `DEBUG=False` unless explicitly turned on. Forgetting a variable should make things *safer*, not leak stack traces.
- **Missing vs empty:** two different meanings, both tested. `"".split(",") == [""]` is a classic bug (`ALLOWED_HOSTS = [""]`).
- **URL anatomy:** scheme, userinfo, host, port, path, query. Percent-encoding (`@` → `%40`) and why `unquote` is needed. Real libraries: `dj-database-url`, `django-environ`.
- **Don't leak secrets in errors:** error messages and logs get shipped to third parties. Tested with an assertion, not a promise.
- **Static typing as a test:** mypy found the `str | None` problem before running anything. `@overload` describes "return type depends on the argument". `TypedDict` gives typed dict keys.
- **Liveness vs readiness:** `/healthz` proves the process is alive; it must not depend on the DB (otherwise a DB blip restarts healthy app servers, and keep-awake pings keep Neon awake). Proven with a query-count test.
- **HTTP details that matter in production:** HEAD support, 405 for wrong methods, no redirect on the health URL.
- **Test data design:** distinct values (`alice`/`s3cret`/`shop`) so swapped fields can't pass; never commit real credentials in tests.
 
## 9. Notes / issues during this step
 
- Part B: working copies were CRLF; `git rm --cached -r -q .` + `git reset --hard` → `i/lf w/lf`, tree still clean.
- C1: first green wrote `return default` (copied from `env_bool`) → mypy `[return-value]` caught it; pytest was green.
- C3b: overfit `item != " "` → triangulated with 8 `pytest.param` cases → transform-then-filter order bug fixed by the generator refactor. Duplicate test name caught by ruff **F811** (shadowed test never ran: 36 collected, not 37).
- D: first green hand-split the URL with `split(":")`; refactored to `urlsplit` under the D1 test; hand-split query replaced by `parse_qsl` (D3b). Guard widened early → D5/D6 proven by mutations (`!= "postgres"`, empty set, removed guard, leaky message that still contains "scheme").
- E: decision changed mid-step: **no `load_dotenv`**; `python-dotenv` removed (`fa9f1e6`). E4 probe printed `True` with no source → traced to `.vscode/settings.json` `python.terminal.useEnvFile: true` → set `false`, killed terminals → `False`. uv `--env-file` drops backslashes (`D:\portfolio\.env` → `D:portfolio.env`): use forward slashes (`../.env`). Precedence: real env var beats `--env-file`.
- F: volume was initialized with `change-me`; default URL uses `portfolio` → `password authentication failed` (tried `::1` and `127.0.0.1`). Fixed: `.env` passwords → `portfolio`, `docker compose down -v`, `up -d`, `migrate` with no env file.
- F: Compose warned `"rqie_c_" variable is not set`: a `$` in `DJANGO_SECRET_KEY` inside `.env` → replace/quote it.
- G: mutation run showed two guards: G2 counts queries (needs `django_db`), G1 (no mark) is blocked by pytest-django's DB blocker. pytest-django runs `django_db` tests first.
- Commit message nit: `ad17ac0` "endpoint(no DB" (missing space); left as is or reworded before push.
- Laptop (Part J): only `docker-compose.yml` was `w/crlf` → `Remove-Item` + `git checkout --`. No `.vscode/settings.json` there. `migrate` failed with `password authentication failed` even on a fresh volume: Docker bound IPv4 only (`0.0.0.0:5432`), yet `::1` answered → native **PostgreSQL 17** service on 5432. Stopped it and set startup to Manual from an admin shell (first try failed: "Access is denied" in a non-admin terminal; second try pasted a whole transcript into the admin shell). Then 18 migrations, **51 passed**.
 