# Testing map — every technique, where it lives in this project

> Rule (2026-12-15): when we touch a topic, cover its **full scope** — every variety and scenario — not only the one the step needs. For testing, this file is the checklist. Tick a row when you've used it for real in this repo, and write the commit or file next to it.

Legend: ✅ used · 🔜 next natural place · ⏳ later milestone

## 1. Test levels (the pyramid)

| Level | What it proves | Speed | Where here | Status |
| --- | --- | --- | --- | --- |
| **Unit** | One function/class, no I/O | ms | `tests/test_env.py` (`env`, `env_bool`, `env_list`, `parse_database_url`) | ✅ Step 3 |
| **Integration** | Our code + a real dependency (Postgres, Django ORM) | 10s–100s ms | `/healthz` query-count test with `django_db` (`ad17ac0`); models/queries in M1 | ✅ Step 3 · ⏳ M1 |
| **API / functional** | HTTP in, JSON out, through URL routing + views | ms–s | Django `client` on `/healthz` (`ad17ac0`); DRF `APIClient` in M2 | ✅ Step 3 · ⏳ M2 |
| **Contract** | API matches its OpenAPI schema; frontend types match backend | s | `schemathesis` against the OpenAPI schema; generated TS types | ⏳ M2–M3 |
| **End-to-end (E2E)** | A real browser clicks through the real stack | s–min | Playwright against `docker compose up` | ⏳ M4 |
| **Smoke** | "Did the deploy come up?" | s | Docker `HEALTHCHECK` → `/healthz` (healthy 🟢 / `sleep infinity` → unhealthy 🔴); runtime image `/healthz` via gunicorn with no DB; Compose `service_healthy` / `service_completed_successfully` gates (`3fddbf4`, `93b07b8`) | ✅ Step 4 · ⏳ M7 |
| **Environment parity** | Same suite passes on another OS/runtime | s | `docker compose run --rm backend pytest` → 51 passed on linux / 3.13.18 / `db:5432` (host: win32 / 3.13.17 / `localhost`) | ✅ Step 4 · 🔜 Step 5 CI |
| **Security probes** | Image hardening really applies | s | `docker run … id` → uid 10001; `touch /app/x` → Permission denied | ✅ Step 4 · 🔜 Step 5 CI |
| **Performance / load** | Latency and throughput under load | min | `locust` against the API | ⏳ after M7 |

## 2. pytest building blocks

| Technique | What it's for | Example in this repo | Status |
| --- | --- | --- | --- |
| Plain `assert` + pytest's diff | Readable failures without assert methods | every test | ✅ |
| `@pytest.mark.parametrize` | Same rule, many inputs | `env_bool` true/false values | ✅ |
| `pytest.param(..., id=...)` | Readable case names | `test_env_list_drops_blank_items[tab]` | ✅ Step 3 |
| `pytest.raises(match=...)` + `excinfo` | Expected exceptions and their message | `rejects_other_schemes` (+ no password leak) | ✅ Step 3 |
| **Built-in fixtures** `monkeypatch` | Change env vars / attributes for one test, auto-undone | `setenv` / `delenv` | ✅ |
| Built-in fixtures `tmp_path`, `capsys`, `caplog` | Temp files, captured stdout, captured logs | Vault-rendered secrets file; asserting a warning is logged | 🔜 Step 4 / 4b |
| **Custom fixtures** + `conftest.py` | Shared setup, dependency injection for tests | `api_client`, `project` fixtures | ⏳ M1–M2 |
| Fixture **scopes** (`function` / `module` / `session`) and `yield` teardown | Expensive setup once; clean up after | session-scoped Vault dev server fixture | ⏳ Step 4b |
| Fixture **factories** ("factory as fixture") | A fixture that returns a function to build objects | `make_project(category=...)` | ⏳ M1 |
| Markers (`@pytest.mark.slow`, `-m "not slow"`) | Run subsets in CI vs locally | mark E2E/Vault tests | ⏳ |
| `-k`, node IDs, `--lf`, `-x`, `-s`, `-rP`, `-v` | Selecting and debugging tests | used in Step 3 | ✅ |
| `xfail` / `skip` / `skipif` | Known bugs, platform-specific tests | `skipif(sys.platform == "win32")` for a Linux-only check | ⏳ |

## 3. pytest-django

| Technique | Example | Status |
| --- | --- | --- |
| `client` (Django test client) | `client.get("/healthz")`, `client.post(...)` → 405 | ✅ Step 3 |
| `@pytest.mark.django_db`, throwaway test DB | `test_portfolio` created/destroyed | ✅ Step 3 |
| `django_assert_num_queries` (wraps `CaptureQueriesContext`) | `/healthz` makes 0 queries (`ad17ac0`); N+1 guard in M2 | ✅ Step 3 · ⏳ M2 |
| DB blocker (no mark → `RuntimeError`) | G1 has no mark, so any DB touch fails (seen in the mutation run) | ✅ Step 3 |
| Test ordering (DB tests first) | why `test_healthz.py` shows up twice in the run | ✅ Step 3 (observed) |
| `settings` fixture | Override a setting for one test | `DEBUG=False` behaviour, `ALLOWED_HOSTS` | 🔜 |
| `--reuse-db`, `transaction=True` | Faster runs; testing real commits | ⏳ M1 |
| `admin_client`, `django_user_model` | Admin pages, users | ⏳ M1 |

## 4. Test doubles (the vocabulary interviewers use)

| Double | Definition | Where it fits here | Status |
| --- | --- | --- | --- |
| **Dummy** | Passed but never used | placeholder args | ⏳ |
| **Stub** | Returns canned answers | a Vault client stub returning a fixed secret | ⏳ Step 4b |
| **Spy** | Records how it was called | assert the Vault path that was read | ⏳ Step 4b |
| **Mock** | Pre-programmed expectations; fails if not called as expected | `unittest.mock.Mock` / `pytest-mock`'s `mocker`, `assert_called_once_with` | ⏳ Step 4b |
| **Fake** | A working lightweight implementation | `FakeSecretStore` (a dict) behind the same interface as Vault | ⏳ Step 4b |
| **`monkeypatch` vs `mock.patch`** | Swap a real thing for a test | env vars (monkeypatch) vs a function/class (`mocker.patch`) | ✅ / ⏳ |
| `autospec=True` | Mock that keeps the real signature, so typos fail | Vault client mock | ⏳ |
| HTTP-level fakes | `respx` / `responses` / VCR-style recordings | Neon/Render API calls, if any | ⏳ |
| Time control | `freezegun` / `time-machine` | "secret expires", "published date" | ⏳ M1 |

Rule of thumb: **mock at the boundary you own** (wrap Vault in a small class and mock *that*), never mock what you don't own deeply (e.g. Django internals).

## 5. Test design techniques

| Technique | Example in this repo | Status |
| --- | --- | --- |
| Red → green → refactor, one test at a time | all of Step 3 | ✅ |
| **Red for the right reason** | `client.post("healthz")` (no `/`) gave `404 == 405`, not the predicted `200 == 405` | ✅ Step 3 |
| **One behavior per test** | split "strips **and** drops" into two tests | ✅ Step 3 |
| **Triangulation** (more examples to kill a hard-coded green) | `item != " "` overfit → 8 cases | ✅ Step 3 |
| **Equivalence partitioning + boundary values** | one case per class of blank items | ✅ Step 3 |
| **Mutation check** (break code, see red) | `if not value`, broken scheme set, leaky message, query in `/healthz` | ✅ Step 3 |
| **Guard-rail tests** (protect a design rule) | `/healthz` must make 0 queries | ✅ Step 3 |
| Automated mutation testing | `mutmut` on `config/env.py` | 🔜 after Step 3 |
| **Property-based testing** | `hypothesis`: "no item from `env_list` is blank or padded", "parse(build(url)) round-trips" | 🔜 after Step 3 |
| Distinct test data (`alice`/`s3cret`/`shop`) | catches swapped fields | ✅ |
| Arrange–Act–Assert / Given–When–Then | structure every test | ✅ (implicit) |
| Testing config, not just code | `git check-attr`, `configfile:` line, mypy red/green, env-source experiments; Step 4: `.dockerignore` `**/` mutation, `uv sync --locked` on a stale lock, `${VAR:?}` fail-fast, healthcheck mutation, migrate gate (wrong password → exit 1), `docker build --check`, `docker compose config --quiet`, `git diff --check` | ✅ Steps 1–4 |
| Check the effect, not a proxy | upload size shrank without `.dockerignore` (incremental sync) → `ls /app` was the real signal; "3.4 s" vs predicted 10 s → `docker events` | ✅ Step 4 |
| Static analysis as tests | mypy `[return-value]` and `[arg-type]`, ruff `F811` shadowed test | ✅ Step 3 |
| Regression test for every bug | empty-vs-missing env var | ✅ |
| Snapshot / golden-file tests | OpenAPI schema snapshot | ⏳ M2 |

## 6. Coverage and CI

| Technique | Status |
| --- | --- |
| `pytest-cov` (line + **branch** coverage), report missing lines | 🔜 Step 5 |
| Coverage is a floor, not a goal (100% ≠ correct; mutation testing shows why) | 🔜 Step 5 |
| CI with a real Postgres 18 service | 🔜 Step 5 |
| Run the suite inside the dev image in CI (same as `docker compose run --rm backend pytest`) | 🔜 Step 5 |
| Parallel tests `pytest-xdist` | ⏳ when slow |
| Flaky test handling (no sleeps; fix, don't retry) | ⏳ |

## 7. Frontend (M3+)

Vitest unit tests · React Testing Library (test behaviour, not implementation) · MSW for API mocking · Playwright E2E · accessibility checks (`axe`).
