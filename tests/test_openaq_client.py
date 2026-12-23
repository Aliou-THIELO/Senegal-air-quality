import time
from datetime import UTC, datetime

import httpx
import pytest

from senegal_air_quality.openaq_client import fetch_hours, make_client

START = datetime(2026, 12, 1, tzinfo=UTC)
END = datetime(2026, 12, 2, tzinfo=UTC)


def test_fetch_hours_sends_the_right_request_and_returns_results():
    requests = []

    def fake_api(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json={"results": [{"value": 12.5}, {"value": None}]})

    client = make_client("fake-key", transport=httpx.MockTransport(fake_api))

    rows = fetch_hours(client, sensor_id=42, start=START, end=END)

    assert rows == [{"value": 12.5}, {"value": None}]
    sent = requests[0]
    assert sent.url.path == "/v3/sensors/42/hours"
    assert sent.headers["X-API-Key"] == "fake-key"
    assert sent.url.params["datetime_from"] == "2026-12-01T00:00:00+00:00"
    assert sent.url.params["datetime_to"] == "2026-12-02T00:00:00+00:00"
    assert sent.url.params["limit"] == "1000"


@pytest.mark.parametrize(
    ("total", "expected_pages"),
    [(2500, [1, 2, 3]), (1000, [1, 2])],
)
def test_fetch_hours_reads_every_page(total, expected_pages):
    pages = []

    def fake_api(request: httpx.Request) -> httpx.Response:
        page = int(request.url.params.get("page", "1"))
        pages.append(page)
        first = (page - 1) * 1000
        values = range(first, min(first + 1000, total))
        return httpx.Response(200, json={"results": [{"value": v} for v in values]})

    client = make_client("fake-key", transport=httpx.MockTransport(fake_api))

    rows = fetch_hours(client, sensor_id=42, start=START, end=END)

    assert len(rows) == total
    assert [row["value"] for row in rows] == list(range(total))
    assert pages == expected_pages


@pytest.mark.parametrize("status", [401, 404])
def test_permanent_error_is_raised_without_retry(status):
    calls = []

    def fake_api(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(status, json={"detail": "refused"})

    client = make_client("fake-key", transport=httpx.MockTransport(fake_api))

    with pytest.raises(httpx.HTTPStatusError, match=str(status)):
        fetch_hours(client, sensor_id=42, start=START, end=END)

    assert len(calls) == 1


@pytest.mark.parametrize(
    ("statuses", "expected_waits"),
    [([503, 503, 200], [1, 2]), ([429, 200], [60])],
)
def test_temporary_error_is_retried_after_a_wait(monkeypatch, statuses, expected_waits):
    waits = []
    monkeypatch.setattr(time, "sleep", waits.append)
    replies = iter(statuses)

    def fake_api(request: httpx.Request) -> httpx.Response:
        return httpx.Response(next(replies), json={"results": [{"value": 12.5}]})

    client = make_client("fake-key", transport=httpx.MockTransport(fake_api))

    assert fetch_hours(client, sensor_id=42, start=START, end=END) == [{"value": 12.5}]
    assert waits == expected_waits


def test_retries_stop_after_four_attempts(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    calls = []

    def fake_api(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(503)

    client = make_client("fake-key", transport=httpx.MockTransport(fake_api))

    with pytest.raises(httpx.HTTPStatusError, match="503"):
        fetch_hours(client, sensor_id=42, start=START, end=END)

    assert len(calls) == 4


def test_network_error_is_retried(monkeypatch):
    waits = []
    monkeypatch.setattr(time, "sleep", waits.append)

    def fake_api(request: httpx.Request) -> httpx.Response:
        if not waits:
            raise httpx.ConnectError("network down")
        return httpx.Response(200, json={"results": [{"value": 12.5}]})

    client = make_client("fake-key", transport=httpx.MockTransport(fake_api))

    assert fetch_hours(client, sensor_id=42, start=START, end=END) == [{"value": 12.5}]
    assert waits == [1]


def test_network_error_is_raised_after_four_attempts(monkeypatch):
    waits = []
    monkeypatch.setattr(time, "sleep", waits.append)

    def fake_api(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("network down")

    client = make_client("fake-key", transport=httpx.MockTransport(fake_api))

    with pytest.raises(httpx.ConnectError):
        fetch_hours(client, sensor_id=42, start=START, end=END)

    assert waits == [1, 2, 4]
