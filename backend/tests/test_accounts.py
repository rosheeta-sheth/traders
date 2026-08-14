import pytest

from backend.accounts import INITIAL_BALANCE, SPREAD, Account


def test_get_creates_new_account_with_initial_balance(isolated_db):
    account = Account.get("Newbie")
    assert account.name == "newbie"
    assert account.balance == INITIAL_BALANCE
    assert account.holdings == {}
    assert account.transactions == []


def test_get_reloads_existing_account(isolated_db):
    Account.get("Warren").deposit(500)
    reloaded = Account.get("Warren")
    assert reloaded.balance == INITIAL_BALANCE + 500


def test_deposit_increases_balance(isolated_db):
    account = Account.get("Warren")
    account.deposit(250)
    assert account.balance == INITIAL_BALANCE + 250


def test_deposit_rejects_non_positive_amount(isolated_db):
    account = Account.get("Warren")
    with pytest.raises(ValueError):
        account.deposit(0)
    with pytest.raises(ValueError):
        account.deposit(-10)


def test_withdraw_decreases_balance(isolated_db):
    account = Account.get("Warren")
    account.withdraw(100)
    assert account.balance == INITIAL_BALANCE - 100


def test_withdraw_rejects_insufficient_funds(isolated_db):
    account = Account.get("Warren")
    with pytest.raises(ValueError):
        account.withdraw(INITIAL_BALANCE + 1)


def test_buy_shares_updates_holdings_and_balance(isolated_db, fixed_price):
    price = fixed_price(100.0)
    account = Account.get("Warren")
    account.buy_shares("AAPL", 10, "diversification")
    expected_cost = price * (1 + SPREAD) * 10
    assert account.holdings["AAPL"] == 10
    assert account.balance == pytest.approx(INITIAL_BALANCE - expected_cost)
    assert len(account.transactions) == 1
    assert account.transactions[0].rationale == "diversification"


def test_buy_shares_rejects_insufficient_funds(isolated_db, fixed_price):
    fixed_price(100.0)
    account = Account.get("Warren")
    with pytest.raises(ValueError):
        account.buy_shares("AAPL", 1_000_000, "too big")


def test_buy_shares_rejects_unrecognized_symbol(isolated_db, fixed_price):
    fixed_price(0.0)
    account = Account.get("Warren")
    with pytest.raises(ValueError):
        account.buy_shares("NOT_REAL", 1, "typo")


def test_sell_shares_updates_holdings_and_balance(isolated_db, fixed_price):
    price = fixed_price(100.0)
    account = Account.get("Warren")
    account.buy_shares("AAPL", 10, "buy")
    balance_after_buy = account.balance
    account.sell_shares("AAPL", 4, "take profit")
    assert account.holdings["AAPL"] == 6
    expected_proceeds = price * (1 - SPREAD) * 4
    assert account.balance == pytest.approx(balance_after_buy + expected_proceeds)


def test_sell_shares_removes_symbol_when_fully_sold(isolated_db, fixed_price):
    fixed_price(100.0)
    account = Account.get("Warren")
    account.buy_shares("AAPL", 5, "buy")
    account.sell_shares("AAPL", 5, "sell all")
    assert "AAPL" not in account.holdings


def test_sell_shares_rejects_overselling(isolated_db, fixed_price):
    fixed_price(100.0)
    account = Account.get("Warren")
    account.buy_shares("AAPL", 2, "buy")
    with pytest.raises(ValueError):
        account.sell_shares("AAPL", 3, "oversell")


def test_calculate_portfolio_value_includes_holdings(isolated_db, fixed_price):
    price = fixed_price(50.0)
    account = Account.get("Warren")
    account.buy_shares("AAPL", 10, "buy")
    value = account.calculate_portfolio_value()
    assert value == pytest.approx(account.balance + price * 10)


def test_get_profit_loss_does_not_raise(isolated_db, fixed_price):
    """Regression test: get_profit_loss used to call calculate_profit_loss()
    with no arguments even though it requires portfolio_value, which raised
    a TypeError any time it was invoked."""
    fixed_price(100.0)
    account = Account.get("Warren")
    account.buy_shares("AAPL", 5, "buy")
    result = account.get_profit_loss()
    assert isinstance(result, float)


def test_get_profit_loss_matches_manual_calculation(isolated_db, fixed_price):
    fixed_price(100.0)
    account = Account.get("Warren")
    account.buy_shares("AAPL", 5, "buy")
    portfolio_value = account.calculate_portfolio_value()
    assert account.get_profit_loss() == pytest.approx(
        account.calculate_profit_loss(portfolio_value)
    )


def test_change_strategy_persists(isolated_db):
    account = Account.get("Warren")
    account.change_strategy("New strategy text")
    assert Account.get("Warren").strategy == "New strategy text"


def test_reset_restores_initial_state(isolated_db, fixed_price):
    fixed_price(100.0)
    account = Account.get("Warren")
    account.buy_shares("AAPL", 5, "buy")
    account.reset("fresh strategy")
    reloaded = Account.get("Warren")
    assert reloaded.balance == INITIAL_BALANCE
    assert reloaded.holdings == {}
    assert reloaded.transactions == []
    assert reloaded.strategy == "fresh strategy"


def test_report_returns_valid_json_with_totals(isolated_db, fixed_price):
    import json

    fixed_price(100.0)
    account = Account.get("Warren")
    account.buy_shares("AAPL", 5, "buy")
    data = json.loads(account.report())
    assert "total_portfolio_value" in data
    assert "total_profit_loss" in data
