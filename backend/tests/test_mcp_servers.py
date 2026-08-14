from backend import mcp_servers


def test_trader_mcp_servers_returns_three_servers():
    servers = mcp_servers.trader_mcp_servers()
    assert len(servers) == 3


def test_researcher_mcp_servers_default_includes_all_tools():
    servers = mcp_servers.researcher_mcp_servers("Warren")
    # fetch, tavily, playwright, sec-edgar, memory
    assert len(servers) == 5


def test_researcher_mcp_servers_respects_disabled_flags(monkeypatch):
    monkeypatch.setattr(mcp_servers, "ENABLE_BROWSER_RESEARCH", False)
    monkeypatch.setattr(mcp_servers, "ENABLE_SEC_EDGAR_RESEARCH", False)
    servers = mcp_servers.researcher_mcp_servers("Warren")
    # fetch, tavily, memory only
    assert len(servers) == 3


def test_memory_server_uses_libsql_without_qdrant_url(monkeypatch):
    monkeypatch.setattr(mcp_servers, "qdrant_url", None)
    server = mcp_servers._memory_server("Warren")
    assert server.params.command == "npx"
    assert "mcp-memory-libsql" in server.params.args
    assert server.params.env["LIBSQL_URL"] == "file:./memory/Warren.db"


def test_memory_server_uses_qdrant_when_url_set(monkeypatch):
    monkeypatch.setattr(mcp_servers, "qdrant_url", "http://localhost:6333")
    monkeypatch.setattr(mcp_servers, "qdrant_api_key", None)
    server = mcp_servers._memory_server("Cathie")
    assert server.params.command == "uvx"
    assert "mcp-server-qdrant" in server.params.args
    assert server.params.env["QDRANT_URL"] == "http://localhost:6333"
    assert server.params.env["COLLECTION_NAME"] == "trader-cathie"
    assert "QDRANT_API_KEY" not in server.params.env


def test_memory_server_includes_qdrant_api_key_when_set(monkeypatch):
    monkeypatch.setattr(mcp_servers, "qdrant_url", "http://localhost:6333")
    monkeypatch.setattr(mcp_servers, "qdrant_api_key", "secret-key")
    server = mcp_servers._memory_server("Ray")
    assert server.params.env["QDRANT_API_KEY"] == "secret-key"


def test_tavily_env_never_none():
    """Regression test: TAVILY_API_KEY defaulting to None crashed MCPServerStdio's
    pydantic validation (env values must be str), even when Tavily was never used."""
    assert isinstance(mcp_servers.tavily_env["TAVILY_API_KEY"], str)
