# syntax=docker/dockerfile:1

# ---- base: shared by every stage ---------------------------------------------
FROM python:3.13.18-slim-trixie AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

# Unprivileged user; files stay owned by root so the app can't modify them.
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app

WORKDIR /app
EXPOSE 8000

# Liveness: /healthz never touches the DB. Python instead of curl (not in slim).
HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2).status != 200)"]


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
