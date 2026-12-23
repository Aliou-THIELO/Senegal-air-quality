from datetime import UTC, datetime

import httpx
import pandas as pd

from senegal_air_quality.cli import ingest_all, main, print_stale
from senegal_air_quality.openaq_client import make_client
from senegal_air_quality.storage import read_table, write_table


def test_one_failing_station_does_not_stop_the_others(tmp_path, capsys):
    def fake_api(request: httpx.Request) -> httpx.Response:
        if "/sensors/1/" in request.url.path:
            return httpx.Response(404)
        row = {"value": 12.5, "period": {"datetimeFrom": {"utc": "2026-12-22T00:00:00Z"}}}
        return httpx.Response(200, json={"results": [row]})

    client = make_client("fake-key", transport=httpx.MockTransport(fake_api))
    start = datetime(2026, 12, 22, tzinfo=UTC)
    end = datetime(2026, 12, 23, tzinfo=UTC)

    failed = ingest_all(client, tmp_path, {"Broken": 1, "Working": 2}, start, end)

    assert failed == ["Broken"]
    assert read_table(tmp_path, "measures")["station"].tolist() == ["Working"]
    output = capsys.readouterr().out
    assert "FAILED Broken" in output
    assert "Working: 1 received, 1 valid, 0 rejected" in output


def test_missing_api_key_stops_with_a_clear_message(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPENAQ_API_KEY", raising=False)

    assert main([]) == 2

    assert "OPENAQ_API_KEY" in capsys.readouterr().err


def test_stale_stations_are_printed(tmp_path, capsys):
    print_stale(tmp_path, {"A": 1}, datetime(2026, 12, 23, tzinfo=UTC))
    assert "no measure stored yet" in capsys.readouterr().out

    row = {"station": "A", "datetime_utc": datetime(2026, 12, 1, tzinfo=UTC)}
    write_table(pd.DataFrame([row]), tmp_path, "measures")
    print_stale(tmp_path, {"A": 1, "B": 2}, datetime(2026, 12, 23, tzinfo=UTC))

    output = capsys.readouterr().out
    assert "STALE A: last valid hour 2026-12-01" in output
    assert "STALE B: last valid hour never" in output
