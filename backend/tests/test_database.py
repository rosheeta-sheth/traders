def test_write_and_read_account_roundtrip(isolated_db):
    isolated_db.write_account("Warren", {"name": "warren", "balance": 10_000.0})
    result = isolated_db.read_account("warren")
    assert result == {"name": "warren", "balance": 10_000.0}


def test_read_account_missing_returns_none(isolated_db):
    assert isolated_db.read_account("nobody") is None


def test_write_account_upserts(isolated_db):
    isolated_db.write_account("Warren", {"balance": 1})
    isolated_db.write_account("Warren", {"balance": 2})
    assert isolated_db.read_account("warren") == {"balance": 2}


def test_account_names_are_case_insensitive(isolated_db):
    isolated_db.write_account("WARREN", {"balance": 5})
    assert isolated_db.read_account("warren") == {"balance": 5}


def test_write_and_read_log(isolated_db):
    isolated_db.write_log("Warren", "account", "Bought 10 of AAPL")
    isolated_db.write_log("Warren", "trace", "Started: trading")
    rows = list(isolated_db.read_log("warren", last_n=10))
    assert len(rows) == 2
    # oldest first
    assert rows[0][1] == "account"
    assert rows[1][1] == "trace"


def test_read_log_respects_last_n(isolated_db):
    for i in range(5):
        isolated_db.write_log("Warren", "account", f"event {i}")
    rows = list(isolated_db.read_log("warren", last_n=2))
    assert len(rows) == 2


def test_read_log_scoped_by_name(isolated_db):
    isolated_db.write_log("Warren", "account", "warren event")
    isolated_db.write_log("George", "account", "george event")
    rows = list(isolated_db.read_log("warren"))
    assert len(rows) == 1
    assert rows[0][2] == "warren event"
