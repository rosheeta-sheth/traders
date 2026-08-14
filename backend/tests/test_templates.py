from backend.templates import (
    rebalance_message,
    research_tool,
    researcher_instructions,
    trade_message,
    trader_instructions,
)


def test_researcher_instructions_mentions_same_day_catalysts():
    text = researcher_instructions().lower()
    assert "same-day" in text or "last 24 hours" in text
    assert "8-k" in text


def test_researcher_instructions_mentions_browser_fallback():
    text = researcher_instructions().lower()
    assert "browser" in text


def test_trade_message_asks_for_catalysts():
    text = trade_message("Warren", "value investing", "{}").lower()
    assert "catalyst" in text or "same-day" in text


def test_trader_instructions_includes_name():
    text = trader_instructions("Cathie")
    assert "Cathie" in text


def test_rebalance_message_includes_strategy_and_account():
    text = rebalance_message("Ray", "risk parity", '{"balance": 1000}')
    assert "risk parity" in text
    assert '"balance": 1000' in text


def test_research_tool_returns_nonempty_description():
    assert isinstance(research_tool(), str)
    assert len(research_tool()) > 0
