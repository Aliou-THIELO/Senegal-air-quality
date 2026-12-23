"""Read hourly PM2.5 values from the OpenAQ v3 API. No validation is done here."""

import time
from datetime import datetime

import httpx

BASE_URL = "https://api.openaq.org/v3"
PAGE_SIZE = 1000
TIMEOUT_SECONDS = 30.0
MAX_ATTEMPTS = 4
RATE_LIMIT_WAIT_SECONDS = 60


def make_client(api_key: str, transport: httpx.BaseTransport | None = None) -> httpx.Client:
    """Build the HTTP client. Tests pass a fake transport to avoid the network."""
    return httpx.Client(
        base_url=BASE_URL,
        headers={"X-API-Key": api_key},
        timeout=TIMEOUT_SECONDS,
        transport=transport,
    )


def _get_with_retry(client: httpx.Client, url: str, params: dict) -> httpx.Response:
    """Retry temporary errors (network, 429, 5xx) after a wait; raise any other error at once."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = client.get(url, params=params)
        except httpx.TransportError:
            if attempt == MAX_ATTEMPTS:
                raise
            time.sleep(2 ** (attempt - 1))
            continue
        rate_limited = response.status_code == 429
        temporary = rate_limited or response.status_code >= 500
        if not temporary or attempt == MAX_ATTEMPTS:
            break
        time.sleep(RATE_LIMIT_WAIT_SECONDS if rate_limited else 2 ** (attempt - 1))
    response.raise_for_status()
    return response


def fetch_hours(client: httpx.Client, sensor_id: int, start: datetime, end: datetime) -> list[dict]:
    """Return all raw hourly results of one sensor, reading every page.

    A page with fewer than PAGE_SIZE rows is the last one.
    """
    rows: list[dict] = []
    page = 1
    while True:
        params = {
            "datetime_from": start.isoformat(),
            "datetime_to": end.isoformat(),
            "limit": PAGE_SIZE,
            "page": page,
        }
        response = _get_with_retry(client, f"/sensors/{sensor_id}/hours", params)
        results = response.json()["results"]
        rows.extend(results)
        if len(results) < PAGE_SIZE:
            return rows
        page += 1
