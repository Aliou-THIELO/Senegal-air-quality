from datetime import UTC, datetime

from senegal_air_quality.ingestion import split_valid


def _row(start, value):
    return {"value": value, "period": {"datetimeFrom": {"utc": start}}}


def test_split_valid_keeps_good_rows_and_explains_rejects():
    good = _row("2026-12-22T00:00:00Z", 44.0)
    no_value = _row("2026-12-22T01:00:00Z", None)
    negative = _row("2026-12-22T02:00:00Z", -5.0)
    no_period = {"value": 12.0, "period": None}

    valid, rejects = split_valid("A", 42, [good, no_value, negative, no_period])

    assert len(valid) == 1
    assert valid[0].station == "A"
    assert valid[0].sensor_id == 42
    assert valid[0].datetime_utc == datetime(2026, 12, 22, 0, tzinfo=UTC)
    assert valid[0].pm25 == 44.0
    assert [r["raw"] for r in rejects] == [no_value, negative, no_period]
    assert "pm25" in rejects[0]["reason"]
    assert "pm25" in rejects[1]["reason"]
    assert "datetime_utc" in rejects[2]["reason"]
