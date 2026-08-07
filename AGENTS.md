# AGENTS.md

## Where the code actually is

- The product is the **Python package under `relay/`** — package `relay-ai`, Apache-2.0, version from `relay/VERSION` (currently `4.0.0` via hatchling). All Python work happens there.
- All `app.*` imports assume CWD = `relay/` (there is no top-level package). Run every Python command from `relay/`; never from the repo root.
- The repo root (`README.md`, `ARCHITECTURE.md`, `CLAUDE.md`, `docs/`, root `Dockerfile`, `docker-compose.yml`) describes the old v1/v2 design. The live code is **v4** and far larger: multi-agent supervisor/specialists, workflows, plugins, control-plane, bench/stress, reliability, SSO, secrets, governance. `CLAUDE.md` is a stale subset — trust the code, not it.

## Commands (run from `relay/`)

- Install: `pip install -e ".[dev]"` (pyproject; dev extras = pytest, ruff, mypy, bandit, pip-audit). Flat runtime deps: `pip install -r requirements.txt`.
- Server: `uvicorn app.main:app --reload`
- Tests: `pytest -v` · single file: `pytest tests/test_planner.py -x -q` · coverage: `pytest tests/ --cov=app --cov-report=html` (coverage `fail_under = 80` in pyproject)
- Lint: `ruff check app/` (line-length 120, rules + ignores in pyproject) · Typecheck: `mypy app/` (config in `[tool.mypy]`)
- Security scan: `bandit -r app/ -ll`
- Bench: `python -m app.bench.cli` · stress: `python -m app.stress.cli` (used by CI)
- Migrations: `alembic upgrade head` — `alembic/env.py` overrides the URL from settings; async engine, single initial revision `alembic/versions/001_initial.py`.
- CI (`relay/.github/workflows/ci.yml`) runs from repo root and is the canonical gate: `ruff check relay/`, `mypy relay/app/`, `pytest relay/tests/ -v --cov=app --cov-report=xml`, then `bandit -r relay/app/ -ll`.

## Architecture gotchas

- **Two executor generations coexist.** `app/agent/executor.py` (v1 `AgentExecutor`) is legacy — only referenced by `app/api/routes.py` (never mounted) and `app/evals/runner.py`. The live engine is `app/agent/executor_v2.py` (`AgentExecutorV2`), instantiated in `app/main.py`.
- **Naming trap:** `app/api/routes_v2.py` is mounted at prefix `/api/v1` (it *is* the legacy v1 surface: tasks, approvals, memory, tool routing). `app/api/routes_v3.py` serves `/api/v3` (the multi-agent platform). `app/api/routes.py` is dead code. New endpoints live in `routes_v3.py` or dedicated routers (`workflow_routes.py`, `control_plane_routes.py`, `sso_routes.py`, `plugin_routes`…), all `include_router`-ed in `main.py`.
- Multi-agent platform lives in `app/agents/` (supervisor, registry, specialists, capability_matcher, collaboration) — distinct from the older `app/agent/` single-agent pipeline.
- `app/main.py` `lifespan` wires a lot: `async init_routes_v2`, `init_v3(...)`, `init_workflows()` use DI; new routers must be registered both in an init function and via `app.include_router`.
- Version skew is real: `config.py` default `APP_VERSION=1.0.0`, `main.py` hardcodes `4.0.0`, package uses `VERSION`. `relay/VERSION` is the release source of truth.
- Settings load `.env` relative to CWD (pydantic-settings). When run from `relay/`, the env file must be `relay/.env` (root `.env.example` won't be picked up).

## Test quirks

- `tests/conftest.py` sets env `RATE_LIMIT_ENABLED=false` at import — rating/rate limiter is off for all tests.
- Redis/Postgres (+pgvector) are **optional**: infra tests `pytest.skip("Redis unavailable")` via try/except, so the suite passes headless but with silent skips. Run `docker-compose up -d` (repo root) to actually exercise memory/vector code; app startup also tolerates missing infra (`executor_v2.initialize` suppresses connection errors).
- API tests need auth: log in via `POST /api/v1/auth/login` with default `admin`/`admin`; subsequent calls use `Authorization: Bearer`.
- Async: `pytest-asyncio` with `asyncio_mode = "auto"`; a hand-rolled `event_loop` fixture exists in conftest — don't re-add the built-in loop fixture.
- Shared fixtures in `conftest.py`: `trace_store`, `planner`, `tool_router`, `permission_checker`, `approval_manager`, tool fixtures (`search_tool`, `python_exec_tool`, `api_client_tool`), `auth_manager`, `rbac`, `task_queue`.

## Other components

- Two different dashboards exist — don't guess: root `dashboard/` is Vite+React 18 (`npm run dev`), `relay/dashboard/` is Next.js 14 (`next dev`, `next lint`).
- Python SDK: `relay/relay_sdk/`; TypeScript SDK: `relay/sdk/typescript/`.
- CLI entry point: `relay = "app.cli.main:main"` (subcommands: agents/workflows/cloud/bench/stress/secrets/policies/plugins/sso/config; talks to a running API on `localhost:8000`).

## Committing / workflow

- Branch off `main`; PRs target `main` (per CI triggers and `CONTRIBUTING.md`).
- Follow the verify order used in CI: `ruff check` → `mypy` → `pytest` → `bandit` for anything touching `app/`.

## Current hardening state (v4)

- **Auth is mandatory on `/api/v3`, `/api/v3/workflows`, `/api/v4/plugins`** — router-level `dependencies=[Depends(_require_authentication)]` (or `get_current_user`); only paths ending `/health` and `/metrics` are exempt (`routes_v3.py`). Tests authenticate via `auth_headers` fixture (login `admin`/`admin`).
- **Dev-secret fail-fast guard**: `config.py` refuses to start with the default/blank `SECRET_KEY` unless `ENVIRONMENT=development`; `tests/conftest.py` sets a non-default test `SECRET_KEY` so CI passes the guard.
- **Tool sandbox hardening**: `python_exec` blocks `import os`/`import sys`/builtins, has a max-execution cap; `api_client` blocks private/loopback/metadata addresses (SSRF); `database` tool guards raw DDL and limits result rows; rate-limit middleware has a `RATE_LIMIT_ENABLED` kill switch (off in tests).
- **Memory embeddings are deterministic content hash** n-grams (`app/memory/vector_memory.py`) — no seeded-random/identical-vector embeddings; similar text → higher cosine, identical → 1.0.
- `collaboration` engine (`app/agents/collaboration.py`, `CollaborationEngine`) is instantiated once in `app/main.py` and used by the multi-agent `supervisor`; bench/stress `multi_agent` scenarios require it.
- **Mypy local quirk**: incremental `.mypy_cache` can crash with `AssertionError: Cannot find module for google`; run `python -m mypy --no-incremental app/` (clean, 148 files) instead of plain `mypy app/`.
- **Dashboards**: root `dashboard/` (Vite) and `relay/dashboard/` (Next.js 14) both build clean; Next dashboard only uses real API endpoints via `src/lib/api.ts` (fleet = `/api/v3/agents/fleet`, health = `/api/v3/health`, workflows = `/api/v3/workflows/list`, scores = `/api/v3/bench/scores` + `/api/v3/stress/scores`); no dead nav links; `NEXT_PUBLIC_API_TOKEN` for Bearer auth.