"""Simple forecasts that a model has to beat."""

import pandas as pd

from senegal_air_quality.quality import MAX_GAP_HOURS


def persistence(df: pd.DataFrame) -> pd.Series:
    """Forecast that PM2.5 stays at the last value known, at every horizon.

    The last value is reused for at most MAX_GAP_HOURS missing hours. This
    does not use `pm25_filled`: that column fills a gap only if it turns out
    to be short, which is not known yet when the forecast is made.
    """
    return df.groupby("station")["pm25_clean"].ffill(limit=MAX_GAP_HOURS)
