from datetime import UTC, datetime

import httpx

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
