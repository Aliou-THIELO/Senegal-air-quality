from datetime import UTC, datetime

import httpx
import pandas as pd

from senegal_air_quality.ingestion import (
    ingest_station,
    merge_measures,
    resume_start,
    split_valid,
)
from senegal_air_quality.openaq_client import make_client
from senegal_air_quality.schemas import HourlyMeasure
from senegal_air_quality.storage import read_table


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


def _measure(hour, pm25, station="A"):
    when = datetime(2026, 12, 22, hour, tzinfo=UTC)
    return HourlyMeasure(station=station, sensor_id=42, datetime_utc=when, pm25=pm25)


def test_merging_the_same_measures_twice_changes_nothing():
    measures = [_measure(0, 10.0), _measure(1, 11.0), _measure(0, 7.0, station="B")]

    once = merge_measures(None, measures)
    twice = merge_measures(once, measures)

    assert len(once) == 3
    pd.testing.assert_frame_equal(twice, once)


def test_merge_keeps_the_newest_value_for_the_same_hour():
    stored = merge_measures(None, [_measure(0, 10.0), _measure(1, 11.0)])

    result = merge_measures(stored, [_measure(2, 12.0), _measure(1, 99.0)])

    assert result["datetime_utc"].dt.hour.tolist() == [0, 1, 2]
    assert result["pm25"].tolist() == [10.0, 99.0, 12.0]


def test_resume_start_goes_back_48_hours_but_not_before_first_run():
    first_run = datetime(2025, 12, 1, tzinfo=UTC)
    stored = merge_measures(
        None, [_measure(0, 10.0), _measure(5, 11.0), _measure(9, 7.0, station="B")]
    )

    assert resume_start(stored, "A", first_run) == datetime(2026, 12, 20, 5, tzinfo=UTC)
    assert resume_start(stored, "A", datetime(2026, 12, 21, tzinfo=UTC)).day == 21
    assert resume_start(stored, "C", first_run) == first_run
    assert resume_start(None, "A", first_run) == first_run


def test_second_run_adds_new_and_late_hours_without_duplicates(tmp_path):
    api_values = {0: 10.0, 2: 12.0, 3: None}
    asked_from = []

    def fake_api(request: httpx.Request) -> httpx.Response:
        start = datetime.fromisoformat(request.url.params["datetime_from"])
        asked_from.append(start.hour)
        rows = [
            _row(f"2026-12-22T{hour:02d}:00:00Z", value)
            for hour, value in api_values.items()
            if hour >= start.hour
        ]
        return httpx.Response(200, json={"results": rows})

    client = make_client("fake-key", transport=httpx.MockTransport(fake_api))
    first_run = datetime(2026, 12, 22, tzinfo=UTC)
    end = datetime(2026, 12, 23, tzinfo=UTC)

    counts = ingest_station(client, tmp_path, "A", 42, first_run, end)
    api_values[1] = 11.0  # published late
    api_values[4] = 14.0  # new hour
    ingest_station(client, tmp_path, "A", 42, first_run, end)

    assert counts == {"received": 3, "valid": 2, "rejected": 1}
    assert asked_from == [0, 0]
    measures = read_table(tmp_path, "measures")
    assert measures["datetime_utc"].dt.hour.tolist() == [0, 1, 2, 4]
    rejects = read_table(tmp_path, "rejects")
    assert len(rejects) == 1
    assert "pm25" in rejects["reason"].iloc[0]
