"""Values the model has to forecast."""

from collections.abc import Iterable

import pandas as pd

HORIZONS = (1, 3, 6)


def add_targets(df: pd.DataFrame, horizons: Iterable[int] = HORIZONS) -> pd.DataFrame:
    """Return a copy of df with one `target_{h}h` column per horizon.

    The target is `pm25_clean` h rows later in the same station. Input must be
    the apply_quality_rules output: its complete hourly grid is what makes h
    rows equal h hours. Targets are never filled values, because scoring a
    forecast on copied values would flatter persistence.
    """
    result = df.copy()
    by_station = result.groupby("station")["pm25_clean"]
    for h in horizons:
        result[f"target_{h}h"] = by_station.shift(-h)
    return result
