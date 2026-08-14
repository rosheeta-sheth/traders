from datetime import datetime, timedelta, timezone

from backend.market_simulator import simulated_price


def test_same_ticker_and_time_gives_same_price():
    when = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert simulated_price("AAPL", when) == simulated_price("AAPL", when)


def test_different_tickers_give_different_prices():
    when = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert simulated_price("AAPL", when) != simulated_price("MSFT", when)


def test_price_is_positive_and_reasonable():
    when = datetime(2026, 1, 1, tzinfo=timezone.utc)
    price = simulated_price("TSLA", when)
    assert price > 0
    assert price < 2000  # base is 20-500, swing is +/-40%, generous ceiling


def test_price_wanders_smoothly_day_to_day():
    """Adjacent days shouldn't jump wildly - it's a smooth walk, not noise."""
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    prices = [simulated_price("NVDA", base + timedelta(days=i)) for i in range(5)]
    for a, b in zip(prices, prices[1:]):
        # day-over-day change should be a small fraction of price, not a jump
        assert abs(a - b) / a < 0.25


def test_unknown_ticker_still_returns_a_price():
    when = datetime(2026, 1, 1, tzinfo=timezone.utc)
    price = simulated_price("NOT_A_REAL_TICKER", when)
    assert isinstance(price, float)
    assert price > 0
