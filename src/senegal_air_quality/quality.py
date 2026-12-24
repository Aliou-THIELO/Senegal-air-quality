"""Quality rules applied after validation. Raw values are never modified."""

import pandas as pd

MAX_PM25 = 500.0
MAX_GAP_HOURS = 3
MIN_ZERO_RUN = 24


def _complete_hourly_grid(df: pd.DataFrame) -> pd.DataFrame:
    """Add missing hours per station as rows with empty values."""
    parts = []
    for station, group in df.groupby("station", sort=True):
        hourly = group.set_index("datetime_utc").sort_index().asfreq("h")
        hourly["station"] = station
        parts.append(hourly.reset_index())
    return pd.concat(parts, ignore_index=True)


def _fill_short_gaps(values: pd.Series, max_gap: int = MAX_GAP_HOURS) -> pd.Series:
    """Forward-fill runs of missing values only if the run is <= max_gap long."""
    missing = values.isna()
    run_id = (~missing).cumsum()
    run_length = missing.groupby(run_id).transform("sum")
    return values.where(~missing | (run_length > max_gap), values.ffill())


def _in_long_zero_run(values: pd.Series, min_run: int = MIN_ZERO_RUN) -> pd.Series:
    """Flag zeros that belong to a run of at least min_run zeros.

    Only a measured non-zero value ends a run: a missing hour does not prove
    that a stuck sensor recovered. The run length is known only afterwards,
    so a live forecast must not use this flag.
    """
    is_zero = values.eq(0)
    run_id = (values.notna() & ~is_zero).cumsum()
    run_length = is_zero.groupby(run_id).transform("sum")
    return is_zero & (run_length >= min_run)


def apply_quality_rules(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df with `pm25_clean` and `pm25_filled` next to raw `pm25`.

    If station and datetime_utc are present, missing hours are first added
    per station, so that gaps are visible.
    pm25_clean: values above MAX_PM25 and zeros in runs of at least
    MIN_ZERO_RUN are masked; shorter runs are kept as real low values.
    pm25_filled: pm25_clean with gaps of at most MAX_GAP_HOURS filled from
    past values only, per station.
    """
    has_time = {"station", "datetime_utc"}.issubset(df.columns)
    result = _complete_hourly_grid(df) if has_time else df.copy()

    pm25 = result["pm25"]
    if has_time:
        stuck = result.groupby("station")["pm25"].transform(_in_long_zero_run).astype(bool)
    else:
        stuck = _in_long_zero_run(pm25)
    result["pm25_clean"] = pm25.where((pm25 <= MAX_PM25) & ~stuck)

    if has_time:
        result["pm25_filled"] = result.groupby("station")["pm25_clean"].transform(_fill_short_gaps)
    return result


def quality_report(df: pd.DataFrame) -> pd.DataFrame:
    """Count, per station, what the quality rules did. Input: apply_quality_rules output."""
    flags = pd.DataFrame(
        {
            "station": df["station"],
            "hours": 1,
            "measured": df["pm25"].notna(),
            "zeros": df["pm25"].eq(0),
            "zeros_masked": df["pm25"].eq(0) & df["pm25_clean"].isna(),
            "above_max": df["pm25"].gt(MAX_PM25),
            "filled": df["pm25_clean"].isna() & df["pm25_filled"].notna(),
            "still_missing": df["pm25_filled"].isna(),
        }
    )
    return flags.groupby("station").sum().astype(int)
