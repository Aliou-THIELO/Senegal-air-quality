"""Find stations whose last valid measure is too old."""

from collections.abc import Iterable
from datetime import datetime, timedelta

import pandas as pd

MAX_AGE = timedelta(hours=24)


def stale_stations(
    measures: pd.DataFrame, stations: Iterable[str], now: datetime
) -> dict[str, datetime | None]:
    """Return the last hour of each station older than MAX_AGE, None if it has no measure."""
    last_hours = measures.groupby("station")["datetime_utc"].max()
    stale = {}
    for station in stations:
        last = last_hours.get(station)
        if last is None or now - last > MAX_AGE:
            stale[station] = last
    return stale
