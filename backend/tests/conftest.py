"""Shared test setup.

Sets safe, fake environment variables *before* any `backend` module is imported,
since several modules (market data clients, DB path) read env vars at import time.
This lets the whole test suite run with no real API keys or `.env` file.
"""
import os
import sys
import tempfile
from pathlib import Path

import pytest

# Make `import backend.xxx` work regardless of the directory pytest is invoked from.
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Isolated, disposable sqlite DB for the whole test session.
_TEST_DB = Path(tempfile.gettempdir()) / "trading_floor_test_accounts.db"
_TEST_DB.unlink(missing_ok=True)
os.environ.setdefault("ACCOUNTS_DB_PATH", str(_TEST_DB))

# Fake credentials so importing modules that construct API clients never crashes.
os.environ.setdefault("OPENAI_API_KEY", "sk-test-not-real")
os.environ.setdefault("TAVILY_API_KEY", "test-tavily-key")
os.environ.setdefault("PUSHOVER_USER", "test-pushover-user")
os.environ.setdefault("PUSHOVER_TOKEN", "test-pushover-token")
os.environ.setdefault("SEC_EDGAR_USER_AGENT", "Test Suite (test@example.com)")
# No MASSIVE_API_KEY / QDRANT_URL on purpose: exercises the "no external service
# configured" fallback paths (simulated prices, libsql memory) that must work
# out of the box.
os.environ.pop("MASSIVE_API_KEY", None)
os.environ.pop("QDRANT_URL", None)


@pytest.fixture()
def isolated_db(monkeypatch, tmp_path):
    """Point backend.database at a fresh sqlite file for a single test."""
    from backend import database

    db_path = tmp_path / "accounts.db"
    monkeypatch.setattr(database, "DB", str(db_path))
    database.ensure_schema(str(db_path))
    return database


@pytest.fixture()
def fixed_price(monkeypatch):
    """Make backend.accounts.get_share_price deterministic for a test."""
    from backend import accounts

    def _set(price: float = 100.0):
        monkeypatch.setattr(accounts, "get_share_price", lambda symbol: price)
        return price

    return _set
