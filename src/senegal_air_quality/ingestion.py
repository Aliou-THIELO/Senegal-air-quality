"""Turn raw OpenAQ rows into validated measures. Invalid rows are kept with a reason."""

import json
from datetime import datetime, timedelta
from pathlib import Path

import httpx
import pandas as pd
from pydantic import ValidationError

from senegal_air_quality.openaq_client import fetch_hours
from senegal_air_quality.schemas import HourlyMeasure
from senegal_air_quality.storage import read_table, write_table

LOOK_BACK = timedelta(hours=48)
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
    """Return LOOK_BACK before the last stored hour, to catch hours published late."""
    if existing is None:
        return first_run
    last = existing.loc[existing["station"] == station, "datetime_utc"].max()
    return first_run if pd.isna(last) else max(first_run, last.to_pydatetime() - LOOK_BACK)


def _read_or_none(root: str | Path, name: str) -> pd.DataFrame | None:
    try:
        return read_table(root, name)
    except FileNotFoundError:
        return None


def _merge_rejects(
    existing: pd.DataFrame | None, station: str, sensor_id: int, rejects: list[dict]
) -> pd.DataFrame:
    """Add rejects to the stored ones; the same row rejected twice is kept once."""
    new = pd.DataFrame(
        {
            "station": station,
            "sensor_id": sensor_id,
            "reason": [r["reason"] for r in rejects],
            "raw": [json.dumps(r["raw"], sort_keys=True) for r in rejects],
        }
    )
    merged = new if existing is None else pd.concat([existing, new], ignore_index=True)
    return merged.drop_duplicates(ignore_index=True)


def ingest_station(
    client: httpx.Client,
    root: str | Path,
    station: str,
    sensor_id: int,
    first_run: datetime,
    end: datetime,
) -> dict[str, int]:
    """Fetch, validate and store one station from resume_start. Safe to rerun."""
    stored = _read_or_none(root, "measures")
    start = resume_start(stored, station, first_run)
    rows = fetch_hours(client, sensor_id, start, end)
    valid, rejects = split_valid(station, sensor_id, rows)

    # Rejects first: if the run stops in between, the next one resumes from the same hour.
    if rejects:
        stored_rejects = _read_or_none(root, "rejects")
        write_table(_merge_rejects(stored_rejects, station, sensor_id, rejects), root, "rejects")
    write_table(merge_measures(stored, valid), root, "measures")
    return {"received": len(rows), "valid": len(valid), "rejected": len(rejects)}
