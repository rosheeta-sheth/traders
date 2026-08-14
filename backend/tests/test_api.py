import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(isolated_db, fixed_price, monkeypatch):
    fixed_price(100.0)
    from backend import api as api_module

    # api.py does `from backend import market` and calls market.get_share_price;
    # patch the same module object the fixture already patched accounts with,
    # so holdings valuation in the API matches what the fixture set up.
    monkeypatch.setattr(api_module.market, "get_share_price", lambda symbol: 100.0)

    from backend.accounts import Account

    Account.get("Warren").buy_shares("AAPL", 3, "test holding")

    return TestClient(api_module.app)


def test_get_traders_returns_roster(client):
    response = client.get("/api/traders")
    assert response.status_code == 200
    names = [t["name"] for t in response.json()]
    assert names == ["Warren", "George", "Ray", "Cathie"]


def test_get_market_returns_source_and_status(client):
    response = client.get("/api/market")
    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "simulator"
    assert body["is_market_open"] is True


def test_get_trader_returns_full_detail(client):
    response = client.get("/api/traders/Warren")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Warren"
    assert body["lastname"] == "Patience"
    assert any(h["symbol"] == "AAPL" for h in body["holdings"])
    assert "portfolio_value" in body
    assert "pnl" in body


def test_get_trader_unknown_name_returns_404(client):
    response = client.get("/api/traders/NotARealTrader")
    assert response.status_code == 404


def test_get_trader_logs_returns_list(client):
    from backend.database import write_log

    write_log("Warren", "account", "test log entry")
    response = client.get("/api/traders/Warren/logs")
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, list)
    assert any(row["message"] == "test log entry" for row in body)


def test_get_trader_logs_unknown_name_returns_404(client):
    response = client.get("/api/traders/NotARealTrader/logs")
    assert response.status_code == 404
