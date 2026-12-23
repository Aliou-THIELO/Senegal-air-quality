"""Turn raw OpenAQ rows into validated measures. Invalid rows are kept with a reason."""

from datetime import datetime

import pandas as pd
from pydantic import ValidationError

from senegal_air_quality.schemas import HourlyMeasure

KEY = ["station", "datetime_utc"]
COLUMN_TYPES = {
    "station": "str",
    "sensor_id": "int64",
    "datetime_utc": "datetime64[us, UTC]",
    "pm25": "float64",
}


def _period_start(raw: dict) -> str | None:
    """Return the UTC start of the hour, or None if the API did not give it."""
    period = raw.get("period") or {}
    return (period.get("datetimeFrom") or {}).get("utc")


def split_valid(
    station: str, sensor_id: int, rows: list[dict]
) -> tuple[list[HourlyMeasure], list[dict]]:
    """Return (valid measures, rejects). Every input row ends up in exactly one of them."""
    valid: list[HourlyMeasure] = []
    rejects: list[dict] = []
    for raw in rows:
        try:
            measure = HourlyMeasure(
                station=station,
                sensor_id=sensor_id,
                datetime_utc=_period_start(raw),
                pm25=raw.get("value"),
            )
        except ValidationError as error:
            reason = "; ".join(f"{e['loc'][0]}: {e['msg']}" for e in error.errors())
            rejects.append({"raw": raw, "reason": reason})
        else:
            valid.append(measure)
    return valid, rejects


def merge_measures(existing: pd.DataFrame | None, new: list[HourlyMeasure]) -> pd.DataFrame:
    """Add new measures to the stored ones: one row per station and hour, newest value wins."""
    rows = [measure.model_dump() for measure in new]
    merged = pd.DataFrame(rows, columns=list(COLUMN_TYPES)).astype(COLUMN_TYPES)
    if existing is not None:
        merged = pd.concat([existing, merged], ignore_index=True)
    return merged.drop_duplicates(KEY, keep="last").sort_values(KEY, ignore_index=True)


def resume_start(existing: pd.DataFrame | None, station: str, first_run: datetime) -> datetime:
    """Return the last stored hour of the station, or first_run if nothing is stored yet."""
    if existing is None:
        return first_run
    last = existing.loc[existing["station"] == station, "datetime_utc"].max()
    return first_run if pd.isna(last) else last.to_pydatetime()
