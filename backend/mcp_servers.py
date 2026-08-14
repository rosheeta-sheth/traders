import os
from pathlib import Path

from agents.mcp import MCPServerStdio, create_static_tool_filter
from dotenv import load_dotenv

from .market import massive_api_key

load_dotenv(override=True)

PROJECT_DIR = str(Path(__file__).resolve().parent.parent)
tavily_env = {"TAVILY_API_KEY": os.getenv("TAVILY_API_KEY", "")}
TIMEOUT = 120

# Feature flags for the newer researcher tools. Each defaults to "on" but can be
# switched off with ENABLE_..._RESEARCH=false, e.g. on machines without Node/uv,
# or to keep a researcher's toolset small and fast.
ENABLE_BROWSER_RESEARCH = os.getenv("ENABLE_BROWSER_RESEARCH", "true").strip().lower() == "true"
ENABLE_SEC_EDGAR_RESEARCH = os.getenv("ENABLE_SEC_EDGAR_RESEARCH", "true").strip().lower() == "true"

qdrant_url = os.getenv("QDRANT_URL")
qdrant_api_key = os.getenv("QDRANT_API_KEY")
sec_edgar_user_agent = os.getenv("SEC_EDGAR_USER_AGENT")

# The market data server for the trader.
# With a key, hand the agent Massive's own market data server, run locally over stdio.
# Without one, use our market server, which serves simulated prices.
if massive_api_key:
    market_params = {
        "command": "uvx",
        "args": [
            "--with",
            "mcp<2",
            "--from",
            "git+https://github.com/massive-com/mcp_massive@v0.10.0",
            "mcp_massive",
        ],
        "env": {"MASSIVE_API_KEY": massive_api_key},
    }
else:
    market_params = {"command": "uv", "args": ["run", "-m", "backend.market_server"], "cwd": PROJECT_DIR}


def trader_mcp_servers() -> list[MCPServerStdio]:
    """The trader's MCP servers: our Accounts server, Push Notification and Market data."""
    params = [
        {"command": "uv", "args": ["run", "-m", "backend.accounts_server"], "cwd": PROJECT_DIR},
        {"command": "uv", "args": ["run", "-m", "backend.push_server"], "cwd": PROJECT_DIR},
        market_params,
    ]
    return [MCPServerStdio(p, client_session_timeout_seconds=TIMEOUT) for p in params]


def _memory_server(name: str) -> MCPServerStdio:
    """Persistent, per-trader research memory.

    With QDRANT_URL set, each trader gets its own Qdrant collection giving true
    semantic ("find me things like this") recall over past research and catalysts.
    Without it, we fall back to the original libsql knowledge-graph memory so the
    project still runs out of the box with no external services configured.
    """
    if qdrant_url:
        env = {
            "QDRANT_URL": qdrant_url,
            "COLLECTION_NAME": f"trader-{name.lower()}",
            "EMBEDDING_MODEL": os.getenv("QDRANT_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
        }
        if qdrant_api_key:
            env["QDRANT_API_KEY"] = qdrant_api_key
        return MCPServerStdio(
            {"command": "uvx", "args": ["mcp-server-qdrant"], "env": env},
            client_session_timeout_seconds=TIMEOUT,
        )
    return MCPServerStdio(
        {
            "command": "npx",
            "args": ["-y", "mcp-memory-libsql"],
            "env": {"LIBSQL_URL": f"file:./memory/{name}.db"},
        },
        client_session_timeout_seconds=TIMEOUT,
    )


def researcher_mcp_servers(name: str) -> list[MCPServerStdio]:
    """The researcher's MCP servers: Fetch, Tavily web search, browsing, filings and Memory.

    Tavily's server offers several tools; we restrict it to web search so the
    researcher reaches for plain search rather than its heavier crawl or deep-research tools.

    Browser (Playwright) and SEC EDGAR filings are opt-out via ENABLE_BROWSER_RESEARCH
    and ENABLE_SEC_EDGAR_RESEARCH, since they add process-startup and tool-count overhead
    that not every environment wants.
    """
    servers = [
        MCPServerStdio(
            {"command": "uvx", "args": ["--with", "mcp<2", "mcp-server-fetch"]},
            client_session_timeout_seconds=TIMEOUT,
        ),
        MCPServerStdio(
            {"command": "npx", "args": ["-y", "tavily-mcp@latest"], "env": tavily_env},
            client_session_timeout_seconds=TIMEOUT,
            tool_filter=create_static_tool_filter(allowed_tool_names=["tavily_search"]),
        ),
    ]

    if ENABLE_BROWSER_RESEARCH:
        # Renders JavaScript-heavy pages (IR sites, paywalled news, earnings-call
        # transcripts) that the plain `fetch` server can't reach, via structured
        # accessibility snapshots rather than screenshots.
        servers.append(
            MCPServerStdio(
                {"command": "npx", "args": ["-y", "@playwright/mcp@latest"]},
                client_session_timeout_seconds=TIMEOUT,
            )
        )

    if ENABLE_SEC_EDGAR_RESEARCH:
        # Same-day 8-K filings are the highest-signal source for "company just
        # announced a new initiative" style catalysts, plus Form 4 insider activity.
        edgar_env = {"SEC_EDGAR_USER_AGENT": sec_edgar_user_agent or f"trading-floor-agent ({name.lower()}@example.com)"}
        servers.append(
            MCPServerStdio(
                {"command": "uvx", "args": ["sec-edgar-mcp"], "env": edgar_env},
                client_session_timeout_seconds=TIMEOUT,
            )
        )

    servers.append(_memory_server(name))
    return servers
