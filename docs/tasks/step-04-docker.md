# Step 4 — Backend in Docker (multi-stage image, Compose, migrations, healthcheck)

> Task file for one step. The big picture lives in `docs/PROGRESS.md`.
> Status: **Done (PC)** · laptop pending (Part J) · Started: 2026-12-15 · Finished (PC): 2026-12-16
> Commits: `8dc3ba1` task file · `0dc0e45` strip trailing whitespace · `6356ae3` gunicorn · `3fddbf4` Dockerfile + `.dockerignore` · `93b07b8` Compose backend + migrate · (docs commit)
> Final signals: host **51 passed** (win32, 3.13.17) · container **51 passed** (linux, 3.13.18) · ruff clean · mypy **11** files · `db` + `backend` **(healthy)**, `migrate` **Exited (0)** · `/healthz` → `{"status": "ok"}` via runserver and gunicorn · runtime **uid 10001**, `/app` read-only · images: runtime **265 MB / 57.8 MB**, dev **403 MB / 90.3 MB**

---

## 1. Goal

Run the Django backend in a container, the same way on the PC, the laptop, CI and (later) Kubernetes:

- `backend/Dockerfile`: **multi-stage**, dependencies installed by **uv** from `uv.lock`, runs as a **non-root** user, small and secret-free build context (`backend/.dockerignore`)
- two final targets from one Dockerfile: **`runtime`** (gunicorn, no dev tools: what prod runs) and **`dev`** (runserver + pytest/ruff/mypy: what Compose runs)
- Compose: `migrate` (one-shot job) → `backend` (starts only after `db` is healthy and `migrate` exited 0), **hot reload** through a bind mount
- `docker compose up` → `http://127.0.0.1:8000/healthz` → `{"status": "ok"}`
- a container **healthcheck** that calls `/healthz`
- the full test suite also passes **inside** the container (51 passed), against Postgres reached by its service name `db`

## 2. Why

- **Parity:** "works on my machine" disappears when every machine runs the same image. The laptop, CI (Step 5) and the clusters (k3s / kubeadm) will all run this image.
- **The image is the deploy unit:** Argo CD, Render and Kubernetes deploy images, not folders. Everything later in the roadmap starts here.
- **Prod server ≠ dev server:** `runserver` is single-threaded-ish, auto-reloads, and is documented as unsafe for production. **gunicorn** is the production WSGI server. gunicorn doesn't run on Windows (it needs `fcntl`, Unix only), so the container is the only place you can run the real prod server locally. That's parity again.
- **Migrations as a separate job:** if every app replica ran `migrate` on startup, three replicas would race each other on the same schema. A one-shot job (Compose service now, Kubernetes Job / Argo CD hook later) runs it **once**, and the app starts only if it succeeded.
- **Non-root:** if someone breaks into the process, they get an unprivileged user who can't modify the code or install anything. Kubernetes `runAsNonRoot: true` will *refuse* to start a root image, so we design for it now.

## 3. Starting state (checked 2026-12-15, read-only)

- Repo root has `docker-compose.yml` with **only `db`** (`postgres:18`, `${POSTGRES_*}` from `.env`, `5432:5432`, named volume `pgdata` at `/var/lib/postgresql`, `pg_isready` healthcheck). Line 8 is whitespace only; **no final newline**.
- `.gitignore`: no final newline (harmless; EditorConfig fixes it next time you save it).
- `backend/` has **no** `Dockerfile` and **no** `.dockerignore`.
- `backend/pyproject.toml`: runtime deps `django~=5.2.20`, `djangorestframework~=3.18.3`, `psycopg[binary]~=3.3.9`. **No production server** yet.
- `settings.py`: everything from env with safe defaults (`DEBUG=False`, `ALLOWED_HOSTS=localhost,127.0.0.1`, `DATABASE_URL` → `localhost:5432`).
- `/healthz`: `@require_safe`, no DB. `.vscode/settings.json` has `useEnvFile: false`. 51 tests.

## 4. What we'll build

| Piece | Where | How we prove it |
| --- | --- | --- |
| `gunicorn` runtime dependency | `backend/pyproject.toml`, `uv.lock` | `uv tree --depth 1`; 51 passed on host |
| `.dockerignore` | `backend/.dockerignore` | build-context size 🔴 big → 🟢 tiny; `ls -a /app` has no `.venv` |
| Dockerfile stages `base` · `builder` · `builder-dev` · `dev` · `runtime` | `backend/Dockerfile` | `docker build --check`; each target builds; `django.get_version()` in builder |
| Non-root + read-only code | `runtime`, `dev` | `id` → `uid=10001(app)`; `touch /app/x` → Permission denied |
| gunicorn, exec-form CMD | `runtime` | `/healthz` 200 **with no database at all**; `docker stop` < 1 s |
| `HEALTHCHECK` → `/healthz` | `base` (inherited) | `docker ps` → `(healthy)`; broken path → `(unhealthy)` |
| Compose `migrate` + `backend` | `docker-compose.yml` | `docker compose ps`; `migrate` exits 0; `/healthz` 200; hot reload; 51 passed in container |

**Decisions (made here, explained in the parts below):**

- **Base image `python:3.13.N-slim-trixie`, pinned to the patch** (Debian 13 "trixie", slim = no compilers or docs). Not Alpine: Alpine uses musl libc, so many wheels (including `psycopg[binary]`) don't fit and would compile from source. Same base in every stage, because a venv only works with the exact Python it was built with.
- **uv copied from its official image, pinned to your version** (`ghcr.io/astral-sh/uv:0.13.15`), only in the builder stages. The runtime image has no uv, no pip cache, no dev tools.
- **venv at `/opt/venv`, code at `/app`.** The dev bind mount replaces `/app` with your folder; if the venv lived in `/app/.venv`, the mount would hide it (classic bug, explained in Part F).
- **`uv sync --locked`:** the build fails if `uv.lock` doesn't match `pyproject.toml`, instead of silently resolving new versions. The image is exactly the lockfile.
- **User `app`, uid/gid 10001**, files owned by **root**: the process can read code, not change it. (10001 avoids clashing with real users on a host, which start at 1000.)
- **No entrypoint script.** Migrations are a Compose service, so there's no shell script to maintain, no CRLF risk, and `CMD` in exec form makes the server PID 1.
- **Healthcheck in Python**, not `curl`: slim images don't ship curl, and adding it just for this grows the image and the attack surface.
- **Backend port published on `127.0.0.1` only:** nobody else on your Wi-Fi can reach your dev server. (We'll use `http://127.0.0.1:8000` in commands, which also avoids the IPv6-`localhost` confusion from the laptop.)
- **Compose passes Django only the variables it needs** (explicit `environment:`), not the whole `.env` (`env_file:`). Least privilege, and it lets us override `DATABASE_URL` to use host `db`.

## 5. Steps

### Part A — Clean, green state + Docker sanity check

```powershell
cd D:\portfolio
git pull
git status
cd backend
uv sync
uv run pytest
uv run ruff check .
uv run mypy .
cd ..
```
- [x] "Already up to date." · working tree clean · "Audited N packages"
- [x] **51 passed** (Postgres must be up: `docker compose up -d` first if pytest errors on connect) · All checks passed! · no issues in **11** source files

Docker itself:
```powershell
docker version --format "client {{.Client.Version}} / server {{.Server.Version}} {{.Server.Os}}/{{.Server.Arch}}"
docker compose version
docker info --format "{{.OperatingSystem}} | builder: {{.ClientInfo.DefaultContext}}"
uv --version
```
- [x] `server … linux/amd64` (Docker Desktop runs Linux containers in a WSL2 VM; your image is **Linux**, not Windows)
- [x] Compose **v2** (`docker compose`, with a space)
- [x] Note your uv version (expected `0.13.15`); the Dockerfile will pin the same one

Why check `Server.Os`: Docker Desktop can also switch to *Windows containers*. Everything here assumes Linux containers.

### Part B — Commit this task file first

Copy this file into the repo as `docs/tasks/step-04-docker.md` (VS Code: new file, paste, save; EditorConfig makes it LF with a final newline).
```powershell
cd D:\portfolio
git ls-files --eol docs/tasks/step-03-env-settings.md
git add docs/tasks/step-04-docker.md
git commit -m "Docs: Step 4 task file (backend in Docker)"
```
- [x] Committed (push at the end of the step, after checking messages with `git log --oneline`)

### Part C — Add gunicorn (production WSGI server)

```powershell
cd D:\portfolio\backend
uv add gunicorn
git diff pyproject.toml
```
- [x] `pyproject.toml` gained `"gunicorn>=X.Y.Z"` in `dependencies` (runtime, **not** the dev group: prod needs it)

Match the project convention (`~=`, compatible release): edit that line to `"gunicorn~=X.Y.Z"` (same numbers), save, then:
```powershell
uv lock
uv sync
uv tree --depth 1
uv run pytest
uv run ruff check .
uv run mypy .
```
- [x] `uv tree` shows `gunicorn vX.Y.Z` as a direct dependency (gunicorn 27 has **no** dependencies of its own; the lock grew by one package)
- [x] 51 passed · ruff clean · mypy 11 files (nothing imports gunicorn, so nothing changes)

**Don't** try `uv run gunicorn …` on Windows: it fails with `ModuleNotFoundError: No module named 'fcntl'`. That's expected and is exactly why the prod server is tested in the container (Part F).

```powershell
git add pyproject.toml uv.lock
git commit -m "Add gunicorn (production WSGI server)"
```

Why `~=X.Y.Z`: allows patch releases (security fixes) via `uv lock --upgrade-package gunicorn`, blocks minor/major upgrades you haven't tested. The **lockfile** still pins the exact version and hashes.

### Part D — 🔴 Write the check first

Same TDD idea, applied to infrastructure: define what "done" looks like as a command, watch it fail.
```powershell
Invoke-RestMethod http://127.0.0.1:8000/healthz
```
- [x] 🔴 `Unable to connect to the remote server` (nothing listens on 8000)

The checks we'll turn green, in order: image builds · runs as non-root · `/healthz` answers from **gunicorn** · Docker reports `(healthy)` · Compose brings up `db → migrate → backend` · hot reload works · 51 tests pass **inside** the container.

### Part E — Build context and `.dockerignore` (🔴 → 🟢)

**The build context** is the folder you pass to `docker build` (here `backend/`). The Docker client sends it to the builder *before* reading any `COPY`. Anything in it can end up in the image.

**E1 — Pick and pin the base image.**
```powershell
docker pull python:3.13-slim-trixie
docker run --rm python:3.13-slim-trixie python --version
```
- [x] Prints `Python 3.13.N`. Write down **N**: you'll pin `python:3.13.N-slim-trixie`.

Why pin the patch: `3.13-slim` is a *moving* tag. A rebuild next month could silently get a new Python and a new Debian package set (remember PG 18 moving `PGDATA`). Pinned = rebuilds are reproducible; you upgrade on purpose. (Even stricter: pin the **digest** `@sha256:…`; we'll do that in CI with Dependabot/Renovate updating it.)

**E2 — A throwaway Dockerfile to see the problem.** `New-Item backend\Dockerfile -ItemType File` → `code backend\Dockerfile`:
```dockerfile
FROM python:3.13.N-slim-trixie
WORKDIR /app
COPY . .
```
(Replace `N`.) From the repo root:
```powershell
docker build --progress=plain --no-cache -t pb:context backend 2>&1 | Select-String "transferring context"
docker run --rm pb:context ls -a /app
```
- [x] 🔴 `transferring context:` shows **tens of MB** (your Windows `.venv` is in there)
- [x] 🔴 `ls` lists `.venv`, `.pytest_cache`, `.mypy_cache`, `.ruff_cache`, `__pycache__` …

Two problems: slow builds (every build uploads the venv), and **leaks**: a stray `.env` or `db.sqlite3` would be baked into an image layer forever (deleting it in a later layer doesn't remove it; `docker history` / `docker save` still has it).

**E3 — 🟢 `.dockerignore`.** `New-Item backend\.dockerignore -ItemType File` → `code backend\.dockerignore`:
```gitignore
# Build context = backend/. Keep it small and secret-free.
# Unlike .gitignore, a bare name matches only at the context root,
# so nested patterns need **/.

# Local environments (Windows venvs never belong in a Linux image)
.venv/
.penv/

# Caches and bytecode
**/__pycache__/
**/*.pyc
.pytest_cache/
.mypy_cache/
.ruff_cache/

# Secrets and local data
**/.env
**/.env.*
db.sqlite3

# Docker files themselves (editing them shouldn't invalidate COPY . layers)
Dockerfile
.dockerignore
```
```powershell
docker build --progress=plain --no-cache -t pb:context backend 2>&1 | Select-String "transferring context"
docker run --rm pb:context ls -a /app
```
- [x] 🟢 context is **a few kB**
- [x] 🟢 `ls` shows only `config`, `manage.py`, `pyproject.toml`, `tests`, `uv.lock`, `.python-version`

**Gotcha to remember (interview-worthy):** `.dockerignore` is **not** `.gitignore`. In `.gitignore`, `__pycache__/` matches at any depth; in `.dockerignore` it only matches at the root. **Prove it:** change `**/__pycache__/` to `__pycache__/`, rebuild, `docker run --rm pb:context ls -a /app/config` → 🔴 `__pycache__` is back → restore `**/` → 🟢.

Clean up the throwaway image: `docker image rm pb:context`.

### Part F — The multi-stage Dockerfile, one stage at a time

Replace the whole `backend\Dockerfile` as you go. Build after each sub-part; don't write all stages blind.

**F1 — `base` + `builder`: install runtime deps with uv**
```dockerfile
# syntax=docker/dockerfile:1

# ---- base: shared by every stage ---------------------------------------------
FROM python:3.13.N-slim-trixie AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

WORKDIR /app


# ---- builder: runtime dependencies into /opt/venv ----------------------------
FROM base AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /uvx /bin/

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1

# Only the dependency files first: this layer is reused until they change.
COPY pyproject.toml uv.lock .python-version ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev
```
Line by line (the *why* is the interview material):
- `# syntax=docker/dockerfile:1` — use the latest stable Dockerfile syntax (needed for `RUN --mount`).
- `PYTHONDONTWRITEBYTECODE=1` — don't write `.pyc` at runtime (the code is read-only for the app user anyway, and in dev it would litter your bind-mounted folder).
- `PYTHONUNBUFFERED=1` — print/log lines reach `docker logs` immediately instead of sitting in a buffer (a crash would otherwise lose the last lines).
- `VIRTUAL_ENV` + `PATH` — `python`, `gunicorn`, `pytest` resolve to the venv, no activation needed (same idea as `uv run`).
- `COPY --from=ghcr.io/astral-sh/uv:…` — copy just the uv binary from its official image. Pinned to your host version, so host and image resolve identically.
- `UV_PROJECT_ENVIRONMENT=/opt/venv` — where `uv sync` puts the venv (outside `/app`, see F4).
- `UV_PYTHON_DOWNLOADS=never` — use the image's Python; if it doesn't satisfy `requires-python`, **fail** instead of quietly downloading another one.
- `UV_LINK_MODE=copy` — the cache mount is a different filesystem, so hardlinks fail (same reason as on your PC).
- `UV_COMPILE_BYTECODE=1` — precompile `.pyc` at build time → faster container start.
- **Layer order** — `COPY pyproject.toml uv.lock` *then* `uv sync`, *then* (later) `COPY . .`. Editing a view doesn't re-download Django. This is the single most important Dockerfile habit.
- `--mount=type=cache` — uv's download cache survives between builds but is **not** in any image layer.
- No `--no-install-project` needed: `pyproject.toml` has no `[build-system]`, so uv treats the project as an app and never installs it as a package.

Build and probe:
```powershell
docker build --check backend
docker build --target builder -t pb:builder backend
docker run --rm pb:builder python -c "import django, rest_framework, psycopg; print(django.get_version(), rest_framework.VERSION, psycopg.__version__)"
docker run --rm pb:builder python -c "import pytest"
```
- [x] `--check`: `Check complete, no warnings found.` (BuildKit's built-in Dockerfile linter; it flags things like `FROM` casing, `ENV key value` legacy syntax, shell-form `CMD`)
- [x] `5.2.20 3.18.3 3.3.10` (the lockfile versions)
- [x] 🔴 on purpose: `ModuleNotFoundError: No module named 'pytest'` → **dev tools are not in the runtime deps**. Good.

**F2 — `runtime`: gunicorn, non-root, exec-form CMD.** Add the user setup and `EXPOSE` to **base** (so `dev` gets them too) and append a `runtime` stage. The full file now:
```dockerfile
# syntax=docker/dockerfile:1

# ---- base: shared by every stage ---------------------------------------------
FROM python:3.13.N-slim-trixie AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

# Unprivileged user; files stay owned by root so the app can't modify them.
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app
EXPOSE 8000


# ---- builder: runtime dependencies into /opt/venv ----------------------------
FROM base AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.15 /uv /uvx /bin/

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1

COPY pyproject.toml uv.lock .python-version ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev


# ---- runtime: what production runs (last stage = default target) -------------
FROM base AS runtime

COPY --from=builder /opt/venv /opt/venv
COPY . .

USER app

CMD ["gunicorn", "config.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--worker-tmp-dir", "/dev/shm", \
     "--no-control-socket", \
     "--access-logfile", "-"]
```
Why each new line:
- `groupadd/useradd --system --uid 10001` — fixed ids, so Kubernetes `runAsUser: 10001` and file permissions are predictable. No home, no login shell.
- `EXPOSE 8000` — documentation only; it publishes nothing (`-p` / `ports:` does).
- `COPY --from=builder /opt/venv /opt/venv` — only the finished venv crosses over; uv, its cache and the dependency files stay behind. **This is what "multi-stage" buys you.** (If a dependency ever needs a C compiler, `build-essential` goes in the builder only.)
- `COPY . .` **without** `--chown` — files stay root-owned → the `app` user can read but not write the code.
- `USER app` — everything after (and the container process) runs unprivileged.
- **Exec-form `CMD [...]`** — gunicorn is **PID 1** and receives `SIGTERM` from `docker stop` / Kubernetes, so it finishes in-flight requests and exits. Shell form (`CMD gunicorn …`) makes `/bin/sh` PID 1, which doesn't forward signals → Docker waits 10 s and `SIGKILL`s.
- `--bind 0.0.0.0:8000` — inside a container, `127.0.0.1` is the container's own loopback; port publishing arrives on the container's network interface, so you must listen on all interfaces.
- `--worker-tmp-dir /dev/shm` — gunicorn workers heartbeat through a temp file; `/dev/shm` is RAM, `/tmp` in a container is the overlay filesystem (can stall and get workers killed). Documented gunicorn advice for Docker.
- `--no-control-socket` — gunicorn ≥ 25.1 opens a control socket for `gunicornc` at `$XDG_RUNTIME_DIR/gunicorn.ctl` or `$HOME/.gunicorn/gunicorn.ctl`. Our user has no home (`--no-create-home`), so it logged `Control server error: [Errno 13] Permission denied: '/home/app'`. Containers are managed by signals and replica counts, not by a socket inside them → disable it (least privilege; one fewer interface).
- `--access-logfile -` — access log to stdout (12-factor: logs are a stream; the platform collects them).
- No `--workers`: gunicorn reads **`WEB_CONCURRENCY`** from the environment (default 1). The platform decides (Render sets it; Kubernetes via the manifest). Config from env, again.

```powershell
docker build --check backend
docker build --target runtime -t portfolio-backend:runtime backend
docker image ls portfolio-backend
docker run --rm portfolio-backend:runtime id
docker run --rm portfolio-backend:runtime touch /app/hacked
```
- [x] `uid=10001(app) gid=10001(app) groups=10001(app)` (🔴 first if you like: comment out `USER app`, rebuild → `uid=0(root)`, restore)
- [x] `touch: cannot touch '/app/hacked': Permission denied`
- [x] Note the image size: ______

**🟢 The Part D check, against gunicorn, with no database at all:**
```powershell
docker run -d --name pb-smoke -p 127.0.0.1:8000:8000 portfolio-backend:runtime
docker logs pb-smoke
Invoke-RestMethod http://127.0.0.1:8000/healthz
```
- [x] Logs: `Starting gunicorn X.Y.Z` · `Listening at: http://0.0.0.0:8000` · `Booting worker with pid: …`
- [x] 🟢 `status : ok`
- [x] `docker logs pb-smoke` now also shows the access-log line `"GET /healthz HTTP/1.1" 200`

No env vars were passed: `settings.py`'s safe defaults (`DEBUG=False`, `ALLOWED_HOSTS=localhost,127.0.0.1`) are enough to boot. And no Postgres is reachable from this container (`localhost` inside it is the container itself), yet `/healthz` is 200. That's the **liveness-without-dependencies** design from Step 3, now proven in a real process.

**Graceful shutdown (PID 1):**
```powershell
Measure-Command { docker stop pb-smoke } | Select-Object TotalSeconds
docker rm pb-smoke
```
- [x] Well **under 1–2 s** (gunicorn handled `SIGTERM`; measured **0.64 s**, exit code **0**)

**Prove the shell-form trap** (no file edits needed: override the command with a shell wrapper):
```powershell
docker run -d --name pb-shell -p 127.0.0.1:8000:8000 portfolio-backend:runtime sh -c "gunicorn config.wsgi:application --bind 0.0.0.0:8000"
Measure-Command { docker stop pb-shell } | Select-Object TotalSeconds
docker rm pb-shell
```
- [x] 🔴 it takes the **whole grace period**, exit code **137** (128 + 9 = SIGKILL): `sh` was PID 1 (`docker exec … cat /proc/1/comm` → `sh`), ignored `SIGTERM`, Docker had to `SIGKILL`. (Fixes: exec form, or `exec gunicorn …` in scripts, or `docker run --init` / `init: true`.)
- Measured on the PC (Engine 29.10.1): the daemon's default grace period is **3 s**, not the classic 10 s (`docker events` showed `kill` → `kill` 3 s apart; no `default-stop-timeout` in the Docker Engine settings). `docker stop --timeout 10` → 10.3 s. Lesson: never rely on a platform's default; set `stop_grace_period` (Compose) / `terminationGracePeriodSeconds` (Kubernetes) on purpose.

**Production checklist preview** (expect warnings; we fix them at M7):
```powershell
docker run --rm portfolio-backend:runtime python manage.py check --deploy
```
- [x] Warnings such as `security.W004` (HSTS), `W008` (SSL redirect), `W009` (insecure `SECRET_KEY`), `W012`/`W016` (secure cookies). Copy the IDs into §9 Notes; they become M7 tasks. (Also M7: static files for `/admin/` under gunicorn via WhiteNoise + `collectstatic`.)

**F3 — `HEALTHCHECK` (🔴 → 🟢 → mutation).** In **base**, right after `EXPOSE 8000`, add:
```dockerfile
# Liveness: /healthz never touches the DB. Python instead of curl (not in slim).
HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2).status != 200)"]
```
- `--start-period=15s` — failures during boot don't count (gunicorn/runserver need a moment).
- `--retries=3` — one slow response doesn't flip it; three in a row does.
- `urlopen` raises on connection errors and 4xx/5xx → uncaught exception → exit 1 → unhealthy. `sys.exit(False)` → exit 0 → healthy.
- In base so **every** target inherits it. Compose can override per service.

```powershell
docker build --target runtime -t portfolio-backend:runtime backend
docker run -d --name pb-smoke -p 127.0.0.1:8000:8000 portfolio-backend:runtime
docker ps --filter name=pb-smoke --format "{{.Names}} {{.Status}}"
```
- [x] First `(health: starting)`; repeat `docker ps …` after ~15 s → 🟢 `(healthy)`
- [x] `docker inspect --format "{{json .State.Health}}" pb-smoke` shows `"ExitCode":0` entries

**Prove it can fail:** same image, same healthcheck, but the server never starts (the command is replaced by `sleep infinity`), with faster timings so you don't wait long:
```powershell
docker run -d --name pb-bad --health-interval 5s --health-retries 2 --health-start-period 5s portfolio-backend:runtime sleep infinity
```
Wait ~20 s:
```powershell
docker ps --filter name=pb- --format "{{.Names}} {{.Status}}"
docker inspect --format "{{range .State.Health.Log}}{{.ExitCode}} {{.Output}}{{end}}" pb-bad
docker rm -f pb-bad pb-smoke
```
- [x] 🔴 `pb-bad … (unhealthy)` with `Connection refused` in the log, while `pb-smoke … (healthy)`
- [x] Both removed

(The `--health-*` flags only override the timings; the check command still comes from the image.)

(Note: plain Docker only *reports* unhealthy; it doesn't restart. Compose `depends_on: condition: service_healthy` and Swarm act on it. **Kubernetes ignores `HEALTHCHECK` entirely** and uses `livenessProbe` / `readinessProbe` in the manifest; we'll point those at `/healthz` later.)

**F4 — `builder-dev` + `dev`: dev tools and runserver.** Insert these two stages **between `builder` and `runtime`** (keep `runtime` last so a plain `docker build` gives the prod image):
```dockerfile
# ---- builder-dev: + dev group (pytest, ruff, mypy, stubs) --------------------
FROM builder AS builder-dev

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked


# ---- dev: what Compose runs locally (source is bind-mounted over /app) -------
FROM base AS dev

COPY --from=builder-dev /opt/venv /opt/venv
COPY . .

USER app

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
```
- `FROM builder AS builder-dev` — reuses the runtime layer; `uv sync` (no `--no-dev`) only **adds** the dev group.
- `dev` copies the code too, so the image works **without** a bind mount (CI in Step 5 will run `pytest` in it).
- **Why the venv is in `/opt/venv`:** Compose mounts your `backend\` folder **over** `/app`. A mount hides whatever the image had at that path. With the venv at `/app/.venv` you'd get the image's venv replaced by your **Windows** `.venv` (useless in Linux) → `python: can't open …` / missing modules. Outside `/app`, the mount can't touch it.

```powershell
docker build --check backend
docker build --target dev -t portfolio-backend:dev backend
docker run --rm portfolio-backend:dev python -c "import pytest, mypy, ruff; print('dev tools ok')"
docker run --rm portfolio-backend:runtime python -c "import pytest"
docker image ls portfolio-backend
```
- [x] `dev tools ok`
- [x] 🔴 (intended) runtime: `No module named 'pytest'`
- [x] Sizes: `dev` ______ > `runtime` ______ (mypy alone is big; none of it ships to prod)

**F5 — See the layer cache and the lockfile guard work.**

Cache: add a word to the docstring in `config/views.py`, then:
```powershell
docker build --progress=plain --target runtime -t portfolio-backend:runtime backend 2>&1 | Select-String "CACHED|uv sync|COPY \. \."
```
- [x] The `uv sync` step is **`CACHED`**; only `COPY . .` re-ran. Undo the docstring edit (`git checkout -- backend/config/views.py`).

Lockfile guard (mutation on purpose): in `backend\pyproject.toml` change `"djangorestframework~=3.18.3"` to `"djangorestframework~=3.18.2"` **without** running `uv lock`, then:
```powershell
docker build --target builder -t pb:builder backend
```
- [x] 🔴 build fails: `The lockfile at uv.lock needs to be updated, but --locked was provided` → the image can never drift from the lock. Undo: `git checkout -- backend/pyproject.toml` → rebuild → 🟢.

History (what's in each layer, nothing secret):
```powershell
docker history portfolio-backend:runtime --format "{{.Size}}`t{{.CreatedBy}}" | Select-Object -First 12
docker image rm pb:builder
```

**Line endings check** (Linux reads this file):
```powershell
git add backend/Dockerfile backend/.dockerignore
git ls-files --eol backend/Dockerfile backend/.dockerignore
```
- [x] Both `i/lf w/lf` (a CRLF Dockerfile breaks `\` line continuations in `RUN`)

Checks and commit:
```powershell
cd backend
uv run pytest
uv run ruff check .
uv run mypy .
cd ..
git status
git commit -m "Add backend Dockerfile (multi-stage, uv, non-root, healthcheck)"
```
- [x] 51 passed · clean · 11 files · committed (`git status` before committing: only the two Docker files staged)

### Part G — Compose: `migrate` + `backend`

Stop anything on port 8000 first (`docker ps`). Make sure `D:\portfolio\.env` has `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=true`, `DJANGO_ALLOWED_HOSTS`, and the three `POSTGRES_*` (it does, from Step 3).

`code docker-compose.yml` → replace the whole file with:
```yaml
# Shared settings for every service that runs the backend image.
# x- keys are ignored by Compose; &backend is a YAML anchor reused with <<: *backend.
x-backend: &backend
  build:
    context: ./backend
    target: dev
  image: portfolio-backend:dev
  environment:
    DJANGO_SECRET_KEY: ${DJANGO_SECRET_KEY:?set DJANGO_SECRET_KEY in .env}
    DJANGO_DEBUG: ${DJANGO_DEBUG:-false}
    DJANGO_ALLOWED_HOSTS: ${DJANGO_ALLOWED_HOSTS:-localhost,127.0.0.1}
    # Inside the Compose network the database is the service name "db", not localhost.
    DATABASE_URL: postgres://${POSTGRES_USER}:${POSTGRES_PASSWORD}@db:5432/${POSTGRES_DB}
  volumes:
    - ./backend:/app

services:
  db:
    image: postgres:18
    environment:
      POSTGRES_USER: ${POSTGRES_USER}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      POSTGRES_DB: ${POSTGRES_DB}
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER} -d ${POSTGRES_DB}"]
      interval: 5s
      timeout: 5s
      retries: 5

  migrate:
    <<: *backend
    command: ["python", "manage.py", "migrate", "--noinput"]
    healthcheck:
      disable: true
    depends_on:
      db:
        condition: service_healthy

  backend:
    <<: *backend
    command: ["python", "manage.py", "runserver", "0.0.0.0:8000"]
    ports:
      - "127.0.0.1:8000:8000"
    depends_on:
      db:
        condition: service_healthy
      migrate:
        condition: service_completed_successfully

volumes:
  pgdata:
```
Why each piece:
- **`x-backend` + anchor `&backend` + `<<: *backend`** — DRY: build, image, env and mount are written once for both services. **Merge is shallow:** a key you set in the service (like `depends_on`) *replaces* the anchor's whole key, it doesn't merge into it. That's why `backend` lists **both** of its dependencies.
- **`${VAR:?message}`** — fail fast: Compose refuses to start if the secret key is missing, instead of passing an empty string. **`${VAR:-default}`** — sensible fallback.
- **`DATABASE_URL` with `@db:5432`** — Compose puts all services on one network with DNS: the hostname `db` resolves to the Postgres container. `localhost` would mean "this container". (If the password ever contains `@ : / %`, it must be percent-encoded here, Step 3 D2.)
- Your **host** workflow keeps working: `db` still publishes `5432`, and `uv run pytest` on Windows uses `localhost:5432` (its default).
- **`migrate`** — a one-shot job: runs, exits. `healthcheck: disable: true` because it never serves HTTP (the inherited `HEALTHCHECK` would be meaningless). `--noinput` = never wait for a prompt in automation.
- **`service_completed_successfully`** — backend starts only if `migrate` **exited 0**. A broken migration stops the deploy instead of starting an app against the wrong schema.
- **`./backend:/app` bind mount** — your edits on Windows appear instantly in the container → `runserver`'s autoreloader restarts. Django's default reloader **polls** file mtimes (StatReloader), which works on Docker Desktop bind mounts even though Windows → Linux file events don't propagate.
- **`127.0.0.1:8000:8000`** — published on loopback only.
- Same `image:` + `build:` on two services: you may see it "built" twice; the second is fully `CACHED`.

Validate before running (config is code: test it):
```powershell
cd D:\portfolio
docker compose config --quiet
docker compose config --services
docker compose config | Select-String "DATABASE_URL"
```
- [x] `--quiet` prints **nothing** (valid)
- [x] Services: `db`, `migrate`, `backend`
- [x] **Three** `DATABASE_URL: postgres://portfolio:portfolio@db:5432/portfolio` lines: `migrate`, `backend`, and the `x-backend` block itself (`config` prints extension fields too). Local dev password only; **never** run `config` like this when real secrets are in `.env`, and never paste its output anywhere

**Prove the fail-fast:** in `.env`, temporarily put `#` in front of `DJANGO_SECRET_KEY`, run `docker compose config --quiet` → 🔴 `required variable DJANGO_SECRET_KEY is missing a value: set DJANGO_SECRET_KEY in .env` → remove the `#` → 🟢.

Start:
```powershell
docker compose up --build -d
docker compose ps -a
docker compose logs migrate
```
- [x] `migrate`: `No migrations to apply.` (your volume already has the 18 from Step 3) and status **`Exited (0)`**
- [x] `db` `(healthy)`; `backend` `(health: starting)` → repeat `docker compose ps` → **`(healthy)`**
```powershell
Invoke-RestMethod http://127.0.0.1:8000/healthz
docker compose logs backend
```
- [x] 🟢 `status : ok` — the Part D check is green through Compose
- [x] Logs show `Starting development server at http://0.0.0.0:8000/` and `"GET /healthz HTTP/1.1" 200`

**Hot reload:** keep a second terminal on `docker compose logs -f backend`. In `backend\config\views.py` temporarily change the response to `{"status": "ok", "reload": "works"}` and save.
- [x] Log: `/app/config/views.py changed, reloading.` then `Starting development server…`
- [x] `Invoke-RestMethod http://127.0.0.1:8000/healthz` shows `reload : works`
- [ ] Revert (`git checkout -- backend/config/views.py`), see it reload again, Ctrl + C the log follower

**Tests inside the container** (Linux, Python 3.13.N, Postgres via `db`):
```powershell
docker compose run --rm backend pytest
```
- [x] **51 passed** — same suite, different OS, different DB host. (`run` starts `db`/`migrate` if needed, doesn't publish ports, `--rm` deletes the container afterwards.) If you see a permission error writing `.pytest_cache`, add `-p no:cacheprovider` and note it in §9.

Optional, same idea: `docker compose run --rm backend ruff check .` · `docker compose run --rm backend mypy .` → same results as on Windows.

**Idempotence and order:**
```powershell
docker compose down
docker compose up -d
docker compose ps -a
```
- [x] Containers recreated; data kept (named volume); `migrate` again `No migrations to apply.` → `Exited (0)`; `backend` healthy. (`down -v` would delete the DB: don't.)

**Prove the gate** (optional mutation): `docker compose run --rm --no-deps -e DATABASE_URL=postgres://portfolio:wrong@db:5432/portfolio migrate` → 🔴 `password authentication failed` and a non-zero exit. In a real `up`, that exit code would keep `backend` from starting.

Host still works:
```powershell
cd backend
uv run pytest
uv run ruff check .
uv run mypy .
cd ..
```
- [x] 51 passed · clean · 11 files

Commit:
```powershell
git diff docker-compose.yml
git ls-files --eol docker-compose.yml
git add docker-compose.yml
git commit -m "Run backend and migrations in Compose (dev target, hot reload, healthcheck)"
git log --oneline -5
git push
```
- [x] `i/lf w/lf` · messages checked **before** `git push` · pushed

### Part H — Tell Claude "check"

Claude reads `D:\portfolio` (read-only): `backend/Dockerfile`, `backend/.dockerignore`, `docker-compose.yml`, `pyproject.toml` + `uv.lock` (gunicorn), line endings, final newlines. Paste any surprising output (not secrets).

### Part I — Docs

- [x] Fill in §9 Notes below (sizes, `check --deploy` IDs, anything that went differently) and copy this file into `docs/tasks/step-04-docker.md`
- [x] `docs/PROGRESS.md`: tick Step 4; **Now** = Step 4b (Vault); §3 machines (base image `python:3.13.N-slim-trixie`); §4 layout (`Dockerfile`, `.dockerignore`); §6 cheat-sheet (commands below); §7 done list; §12 talking points
- [x] `docs/testing-map.md`: **Smoke** row → ✅ Step 4 (container healthcheck + `/healthz` through gunicorn); add "tests run in the container" under §6
- [x] `git commit -m "Docs: Step 4 (backend in Docker) done"` → `git push`

Cheat-sheet additions:
```powershell
docker compose up --build -d          # build (if needed) + start db → migrate → backend
docker compose ps -a                  # include exited one-shot jobs
docker compose logs -f backend        # follow logs (Ctrl + C stops following, not the app)
docker compose run --rm backend pytest
docker compose exec backend python manage.py shell
docker build --target runtime -t portfolio-backend:runtime backend   # prod image
docker build --check backend          # lint the Dockerfile
```

### Part J — Laptop (next time you use it)

- [x] `cd E:\portfolio` → `git status` clean → `git pull`
- [x] `Get-Service *postgres*` → the native PG 17 service is still **Stopped** (it would steal 5432)
- [x] `docker compose up --build -d` → `docker compose ps -a` → `backend (healthy)`, `migrate Exited (0)`
- [x] `Invoke-RestMethod http://127.0.0.1:8000/healthz` → ok
- [x] `docker compose run --rm backend pytest` → **51 passed** · `cd backend; uv sync; uv run pytest` → 51 passed

## 6. Done when

- `backend/Dockerfile` has `base`, `builder`, `builder-dev`, `dev`, `runtime` (last); pinned Python and uv; `uv sync --locked`; venv in `/opt/venv`; user `app` (10001); exec-form CMD; `HEALTHCHECK` on `/healthz`; `docker build --check` clean
- `backend/.dockerignore` keeps the context to a few kB and excludes `.env*`
- runtime image: gunicorn serves `/healthz` with **no DB**, runs as uid 10001, can't write `/app`, stops in < 2 s
- `docker compose up --build -d` → `db` healthy → `migrate` exited 0 → `backend` healthy; `/healthz` ok; hot reload works
- 51 passed on the host **and** in the container · ruff · mypy 11 files · 4–5 small commits pushed · docs updated

## 7. New working rules after this step

- **Two ways to run, both must stay green:** host (`uv run …`, fastest feedback) and container (`docker compose …`, the truth for prod). CI (Step 5) will run the container way.
- New dependency → `uv add` → commit `pyproject.toml` + `uv.lock` → `docker compose up --build -d` (the image needs rebuilding; the bind mount only covers code).
- New env var → `settings.py` (safe default) + `.env.example` + the `x-backend.environment` block in Compose.
- Never put secrets in the Dockerfile (`ENV`, `ARG` and `COPY` all end up in layers/history). Secrets arrive at **run time** (env now, Vault in Step 4b).
- `docker compose down -v` deletes local data. Use plain `down`.

## 8. What this step teaches (interview angle)

- **Multi-stage builds:** build tools and caches stay in the builder; the runtime image gets only the venv and code. Smaller image, smaller attack surface, faster pulls.
- **Layer caching:** order instructions from least to most frequently changing (deps before code). A code edit rebuilds in seconds.
- **Reproducible images:** pinned base patch (+ digest later), pinned uv, `uv sync --locked` (proved: the build fails if the lock is stale).
- **Build context and `.dockerignore`:** what the client uploads; why a stray `.env` in a layer is a leak forever; `.dockerignore` matching differs from `.gitignore` (`**/`).
- **Least privilege:** non-root user with fixed uid, root-owned read-only code; Kubernetes `runAsNonRoot`.
- **PID 1 and signals:** exec-form `CMD` → graceful shutdown on `SIGTERM`; shell form → 10 s then `SIGKILL` (measured). Fixes: exec form, `exec`, `--init`/tini.
- **Dev vs prod server:** runserver (reload, debug) vs gunicorn (pre-fork workers, `WEB_CONCURRENCY`, `/dev/shm` heartbeat). WSGI vs ASGI (gunicorn+uvicorn workers when we need async).
- **Container networking:** `0.0.0.0` vs `127.0.0.1` inside a container; service-name DNS (`db`); publishing on loopback only.
- **Health checks:** Docker `HEALTHCHECK` vs Compose `service_healthy` vs Kubernetes liveness/readiness/startup probes; why liveness must not depend on the DB (proved: healthy with no DB).
- **Migrations as a job, not at startup:** avoids races across replicas; gate the app on the job's exit code (`service_completed_successfully` → Kubernetes Job / Argo CD PreSync hook).
- **Bind mount vs named volume:** source code (live edits) vs data (Docker-managed); a mount hides the image's path → venv outside `/app`.
- **Config as code, tested:** `docker build --check`, `docker compose config --quiet`, `${VAR:?}` fail-fast, mutation runs on the healthcheck and lockfile.
- **12-factor in practice:** config from env (`WEB_CONCURRENCY`, `DATABASE_URL`), logs to stdout, disposable processes (fast start, graceful stop), dev/prod parity.
- **Grace periods:** measured 3 s default here; exec form → 0.64 s / exit 0, shell form → whole period / exit 137. Exit codes: 0 ok, 1 error, 125 docker CLI, 128+N signal (137 SIGKILL/OOM, 143 SIGTERM).
- **Dependency upgrade surprise:** gunicorn 25.1+ control socket vs non-root/no-home → `--no-control-socket` (documented flag, least privilege).
- **Supply chain:** image manifest identical after a comments-only change (reproducible layers); manifest list differs because of the provenance attestation. Production: SBOM + SLSA provenance + signing (cosign / GitHub attestations), admission policy (Kyverno `verifyImages`), deploy by digest.
- **Health-probe log noise:** the Docker healthcheck writes a `/healthz` access line every 10 s; in production, filter or sample probe paths.
- **Compose networking:** per-project network (`portfolio_default`, `db` → `172.18.0.2`) vs default bridge (`172.17.0.1` gateway seen by gunicorn).

## 9. Notes / issues during this step

- Base image pinned: `python:3.13.18-slim-trixie` (digest `sha256:168d3a5d…`) · uv image `0.13.15` (digest `sha256:9e1afff0…`). Host Python is 3.13.17 (fine: `==3.13.*`).
- Image sizes (disk / compressed): runtime **265 MB / 57.8 MB** · dev **403 MB / 90.3 MB** · python base 178 MB / 45.3 MB. Venv layer 73.5 MB, code layer 102 kB; no uv layer in runtime (`docker history`).
- `check --deploy` warnings: not run yet → do it before M7.
- Docker on PC is newer than PROGRESS said: Engine **29.10.1**, Compose **v5.8.1** (builds go through Buildx Bake). Shell is **Windows PowerShell 5.1** (`utf8NoBOM` missing; `ΓÇª` mojibake in `docker history`).
- Part B: pasted task file had a space on every blank line + no final newline. `git show --check` 🔴 → fixed → amended, but `8dc3ba1` was already pushed → `git reset --soft origin/main` + new commit `0dc0e45` (no force push). EditorConfig **does** add final newlines (hex test: `0A`); the paste was the cause.
- Part E: first measurement **147.6 MB** context. A second build reported 1.04 MB **without** a `.dockerignore` (BuildKit incremental context sync) → the `ls` effect check caught it. With `.dockerignore`: ~0.5 kB. Gotcha proven: bare `__pycache__/` matches only at the root (🔴 `config/__pycache__` back) → `**/` 🟢. PS 5.1 edit via `[IO.File]::WriteAllText(…, [Text.UTF8Encoding]::new($false))` (no BOM; 485 bytes before and after).
- A filtered pipe hid a typo (`--progtress`): silence ≠ success; check `$LASTEXITCODE` right after the command.
- F2: `-gid` (one dash → `-g id`) and `--gid` with no value → `groupadd: invalid group ID 'id'`, exit 3. `docker build --check` can't catch tool-argument errors.
- F2: gunicorn 27.0.1 control socket `Permission denied: '/home/app'` → `--no-control-socket`.
- F2: `/` → plain 404 page (DEBUG=False); client IP `172.17.0.1` (bridge gateway, NAT).
- F2: shutdown — exec form 0.64 s / exit 0; shell form 3.4 s / exit 137; daemon default grace **3 s** (see Part F2).
- F3: `pb-bad` (`sleep infinity`) → `(unhealthy)`, `Connection refused`; Docker keeps the last 5 health results.
- F5: cache — only `COPY . .` reran after a code edit; `--locked` 🔴 `Requirements … changed from ~=3.18.3 to ~=3.18.2` → revert → layers CACHED again (cache keyed on content).
- Formatting-only Dockerfile tidy: all CACHED and **identical image manifests** (`d3c85d23…` dev, `5014351e…` runtime).
- G: `docker compose run … pytest` → 51 passed on linux / 3.13.18 / `db:5432`. Reloader fired 4× for edit + revert (editors may write a file more than once per save).
- G8: wrong password → `password authentication failed` (password not printed) → exit **1** → the gate would block `backend`.
- G7: `down` removed the db container too; the new one still had all migrations → data lives in the `pgdata` volume.
