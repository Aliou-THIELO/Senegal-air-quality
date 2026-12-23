"""Turn raw OpenAQ rows into validated measures. Invalid rows are kept with a reason."""

from pydantic import ValidationError

from senegal_air_quality.schemas import HourlyMeasure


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
