"""Command line entry point: python -m senegal_air_quality.cli"""

import argparse
import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import httpx
from dotenv import load_dotenv

from senegal_air_quality.freshness import stale_stations
from senegal_air_quality.ingestion import ingest_station
from senegal_air_quality.openaq_client import make_client
from senegal_air_quality.stations import STATIONS
from senegal_air_quality.storage import read_table


def _utc_date(text: str) -> datetime:
    return datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=UTC)


def ingest_all(
    client: httpx.Client,
    root: str | Path,
    stations: dict[str, int],
    first_run: datetime,
    end: datetime,
) -> list[str]:
    """Ingest every station and return the names of those that failed."""
    failed = []
    for station, sensor_id in stations.items():
        try:
            counts = ingest_station(client, root, station, sensor_id, first_run, end)
        except httpx.HTTPError as error:
            failed.append(station)
            print(f"FAILED {station}: {error}")
        else:
            details = ", ".join(f"{number} {name}" for name, number in counts.items())
            print(f"{station}: {details}")
    return failed


def print_stale(root: str | Path, stations: dict[str, int], now: datetime) -> None:
    """Warn about stations without a recent valid measure."""
    try:
        measures = read_table(root, "measures")
    except FileNotFoundError:
        print("STALE: no measure stored yet")
        return
    for station, last in stale_stations(measures, stations, now).items():
        print(f"STALE {station}: last valid hour {last or 'never'}")


def main(argv: list[str] | None = None) -> int:
    """Return 0 if every station succeeded, 1 if one failed, 2 if the API key is missing."""
    load_dotenv(".env")
    parser = argparse.ArgumentParser(description="Ingest hourly PM2.5 from OpenAQ.")
    parser.add_argument("--root", default=os.environ.get("DATA_ROOT", "data"))
    parser.add_argument("--start", type=_utc_date, default="2025-11-01", help="first run date")
    args = parser.parse_args(argv)

    api_key = os.environ.get("OPENAQ_API_KEY")
    if not api_key:
        print("OPENAQ_API_KEY is missing: set it in .env", file=sys.stderr)
        return 2

    # The current hour is not finished yet: stop at its start, which the API excludes.
    end = datetime.now(UTC).replace(minute=0, second=0, microsecond=0)
    with make_client(api_key) as client:
        failed = ingest_all(client, args.root, STATIONS, args.start, end)
    print_stale(args.root, STATIONS, end)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
