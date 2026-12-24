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


def hourly_profile(df: pd.DataFrame, horizon: int, train_end: pd.Timestamp) -> pd.Series:
    """Forecast the usual value of the station at the target hour of the day.

    The usual value is the median of `pm25_clean` before train_end, so later
    values never influence a forecast. Hours are in UTC, which is also local
    time in Senegal. A station without training data gets no forecast.
    """
    time = df["datetime_utc"]
    train = df[time < train_end]
    hour = train["datetime_utc"].dt.hour
    profile = train.groupby(["station", hour])["pm25_clean"].median()
    target_hour = (time + pd.Timedelta(hours=horizon)).dt.hour
    keys = pd.MultiIndex.from_arrays([df["station"], target_hour])
    return pd.Series(profile.reindex(keys).to_numpy(), index=df.index)
