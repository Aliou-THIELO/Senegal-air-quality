"""Read hourly PM2.5 values from the OpenAQ v3 API. No validation is done here."""

from datetime import datetime

import httpx

BASE_URL = "https://api.openaq.org/v3"
PAGE_SIZE = 1000
TIMEOUT_SECONDS = 30.0


def make_client(api_key: str, transport: httpx.BaseTransport | None = None) -> httpx.Client:
    """Build the HTTP client. Tests pass a fake transport to avoid the network."""
    return httpx.Client(
        base_url=BASE_URL,
        headers={"X-API-Key": api_key},
        timeout=TIMEOUT_SECONDS,
        transport=transport,
    )


def fetch_hours(client: httpx.Client, sensor_id: int, start: datetime, end: datetime) -> list[dict]:
    """Return the raw hourly results of one sensor, first page only for now."""
    params = {
        "datetime_from": start.isoformat(),
        "datetime_to": end.isoformat(),
        "limit": PAGE_SIZE,
    }
    response = client.get(f"/sensors/{sensor_id}/hours", params=params)
    return response.json()["results"]
