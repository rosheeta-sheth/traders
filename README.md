# Trading Floor

Autonomous multi-agent trading floor: four LLM-driven trader agents research
the market over MCP, execute trades against simulated accounts, and stream
results to a small web dashboard.

Each trader is an agent with its own investment strategy, connected to MCP
servers for account management, trade execution, market data, web research,
browsing, SEC filings, push notifications, and persistent memory. A read-only
FastAPI layer serves the same data the frontend renders as a dashboard.

## Project structure

```text
.
├── backend/          FastAPI app, trader/researcher agents, MCP server wiring, tests
├── frontend/          Vite + TypeScript dashboard (uPlot charts)
├── memory/            Docs + setup script for the researcher's persistent memory
├── .env.example       Every environment variable the app uses, with placeholders
├── pyproject.toml     Root uv-managed Python project (backend + dev dependencies)
└── uv.lock
```

Why a root-level Python project instead of one inside `backend/`: the trading
floor launches its own MCP servers (accounts, push, market data) as
subprocesses via `uv run -m backend.<module>`, run from the project root - see
`backend/mcp_servers.py`. That only works if `uv`'s project lives at this
root, with `backend` importable as a package from here.

## Prerequisites

- Python 3.11+
- [uv](https://docs.astral.sh/uv/) (manages the Python environment and runs
  several MCP servers via `uvx`)
- Node.js 20+ and npm (frontend, and a couple of Node-based MCP servers via
  `npx`)
- Internet access when trading agents run: MCP servers for web search,
  browsing, and SEC filings are downloaded/started on demand.

## Installation

```bash
git clone <this-repo>
cd trading-floor

# Python (backend). Installs into a project-local .venv.
uv sync --group dev

# Frontend
cd frontend
npm install
cd ..
```

## Environment setup

```bash
cp .env.example .env
```

Then fill in `.env`. At minimum, for the default configuration
(`USE_MANY_MODELS=false`), you need:

- `OPENAI_API_KEY` - the traders use `gpt-5.4-mini` by default.
- `TAVILY_API_KEY` - web search for the researcher.
- `PUSHOVER_USER` / `PUSHOVER_TOKEN` - push notifications after each run.
- `SEC_EDGAR_USER_AGENT` - required by SEC's fair-access policy whenever
  `ENABLE_SEC_EDGAR_RESEARCH=true` (the default).

Everything else (Massive market data, Qdrant memory, per-provider keys for
`USE_MANY_MODELS=true`) is optional - the app runs out of the box without
them, falling back to a deterministic price simulator and the original
libsql-based memory. See `.env.example` for the full list and what each
variable does, and `memory/README.md` for the memory backends specifically.

## Running it

Seed the four trader accounts (creates `accounts.db` in the current directory
via `ACCOUNTS_DB_PATH`, default `accounts.db`):

```bash
uv run python -m backend.reset
```

Start the read-only API (the frontend's dev server proxies `/api` to this):

```bash
uv run uvicorn backend.api:app --port 8000
```

In another terminal, start the frontend:

```bash
cd frontend
npm run dev
```

Open http://localhost:5173. The dashboard polls the API every 20 seconds.

Run the actual trading loop (this is what calls out to the LLM providers, MCP
servers, and any market/news services you've configured):

```bash
uv run python -m backend.trading_floor
```

By default it runs every `RUN_EVERY_N_MINUTES` (60) while the market is open;
set `RUN_EVEN_WHEN_MARKET_IS_CLOSED=true` to ignore market hours (the built-in
simulator always reports the market as open anyway).

## Development commands

```bash
# Backend tests
uv run pytest

# Backend lint
uv run ruff check backend

# Frontend type-check
cd frontend && npx tsc --noEmit

# Frontend production build
cd frontend && npm run build
```

## Ports and URLs

| What | URL |
|---|---|
| Frontend dev server | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API docs (Swagger) | http://localhost:8000/docs |

## What was verified in this pass (no real credentials needed)

- `uv sync --group dev` - clean install of all backend dependencies.
- `uv run pytest` - **54/54 tests passing**, covering the price simulator,
  sqlite persistence, account buy/sell/P&L logic, prompt templates (including
  the news-catalyst changes), MCP server wiring and feature flags, and the
  FastAPI routes (via `TestClient` and a real `uvicorn` process).
- `uv run ruff check backend` - clean.
- `uv run uvicorn backend.api:app` - starts and serves real HTTP traffic.
- `npm install && npx tsc --noEmit && npm run build` - frontend type-checks
  and builds cleanly.
- `npm run dev` - confirmed the `/api` proxy to the FastAPI backend actually
  works end-to-end.
- `uv run -m backend.accounts_server` (and the other MCP-server modules) -
  importable and constructible the same way `mcp_servers.py` launches them as
  subprocesses.

## What could not be live-tested here (needs your real `.env`)

These all require credentials or services this environment doesn't have:

- Actual LLM calls (trader/researcher agents running end-to-end) - needs
  `OPENAI_API_KEY` (and friends, if `USE_MANY_MODELS=true`).
- Tavily web search - needs `TAVILY_API_KEY`.
- Pushover notifications - needs `PUSHOVER_USER`/`PUSHOVER_TOKEN`.
- SEC EDGAR filings tool - works without a key, but wasn't run live here.
- Playwright browser tool - downloads a browser binary on first use; not
  exercised here.
- Qdrant memory - needs a running Qdrant instance (`QDRANT_URL`). Without it,
  the app automatically uses the original libsql memory instead, which *was*
  exercised implicitly (the fallback branch is unit-tested).
- Massive live market data - needs `MASSIVE_API_KEY`. Without it, the app uses
  the deterministic simulator, which was tested directly.

After adding your `.env`, the fastest way to sanity-check the credential-
dependent parts is to run one trader manually and watch it work through
research and a trade:

```bash
uv run python -c "
import asyncio
from backend.trading_floor import create_traders
asyncio.run(create_traders()[0].run())
"
```

## Known limitations

- The frontend's `src/main.ts` and `src/styles.css` are a **new, minimal
  implementation** written for this pass - the original project only
  contained `index.html`, `package.json`, `tsconfig.json`, and
  `vite.config.ts`; the original dashboard's TypeScript/CSS source was never
  provided, so nothing was overwritten, but nothing was "preserved" either.
  It implements everything `index.html`'s markup expects (market badge,
  per-trader panels with holdings/chart/activity log, returns sidebar, theme
  toggle) against the existing API, but hasn't been visually compared against
  whatever the original looked like.
- `npm audit` reports one moderate, dev-server-only advisory in `esbuild`
  (via Vite 5). A fix requires upgrading to Vite 8, a breaking change not
  applied here to avoid destabilizing the build without a chance to verify
  it thoroughly; production builds aren't affected. Run
  `npm audit fix --force` in `frontend/` if you want to take that upgrade.
- MCP servers launched via `npx`/`uvx` (Tavily, Playwright, SEC EDGAR, Qdrant,
  libsql memory) download on first use and were not started live in this
  environment (no network access to those registries here, and some need
  credentials) - only their *construction* (command/args/env wiring) is
  unit-tested.

## Bugs found and fixed along the way

- `backend/accounts.py`: `Account.get_profit_loss()` called
  `calculate_profit_loss()` with no arguments even though it requires
  `portfolio_value` - would have raised `TypeError` on any call.
- `backend/traders.py`: the four provider `AsyncOpenAI` clients were
  constructed at module import time and raised immediately if their API key
  env var was unset - meaning the whole module failed to import unless *all*
  of `OPENROUTER_API_KEY`, `DEEPSEEK_API_KEY`, `GROK_API_KEY`, and
  `GOOGLE_API_KEY` were set, even for the default single-model configuration
  that doesn't use any of them.
- `backend/mcp_servers.py`: `TAVILY_API_KEY` defaulted to `None` when unset,
  which failed the MCP server's strict string-typed env validation at
  construction time.
- `backend/database.py`: the accounts/logs schema was created once at import
  time against whatever `DB` pointed to then; repointing `DB` afterwards (as
  tests need to, for isolation) left the new path with no tables. Schema
  creation is now a callable (`ensure_schema()`), still run once at import for
  the default path.
- `backend/database.py`: `read_log`'s ordering only sorted by `datetime`,
  which has one-second resolution in SQLite - multiple log writes within the
  same second could come back out of order. Now ties break by `id`
  (insertion order).
