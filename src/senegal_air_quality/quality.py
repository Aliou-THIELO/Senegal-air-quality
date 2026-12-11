"""Quality rules applied after validation. Raw values are never modified."""

import pandas as pd

MAX_PM25 = 500.0
MAX_GAP_HOURS = 3


def _fill_short_gaps(values: pd.Series, max_gap: int = MAX_GAP_HOURS) -> pd.Series:
    """Forward-fill runs of missing values only if the run is <= max_gap long."""
    missing = values.isna()
    run_id = (~missing).cumsum()
    run_length = missing.groupby(run_id).transform("sum")
    return values.where(~missing | (run_length > max_gap), values.ffill())


def apply_quality_rules(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df with `pm25_clean` and `pm25_filled` next to raw `pm25`.

    pm25_clean: values above MAX_PM25 and exact zeros are masked.
    pm25_filled: pm25_clean with gaps of at most MAX_GAP_HOURS filled from
    past values only, per station (rows are assumed hourly and complete).
    """
    result = df.copy()
    pm25 = result["pm25"]
    keep = (pm25 <= MAX_PM25) & (pm25 != 0)
    result["pm25_clean"] = pm25.where(keep)

    if {"station", "datetime_utc"}.issubset(result.columns):
        ordered = result.sort_values(["station", "datetime_utc"])
        result["pm25_filled"] = ordered.groupby("station")["pm25_clean"].transform(_fill_short_gaps)
    return result
