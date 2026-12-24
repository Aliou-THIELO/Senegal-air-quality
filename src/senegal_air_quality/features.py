"""What the model is allowed to know when it makes a forecast."""

import pandas as pd

from senegal_air_quality.quality import MAX_PM25


def make_features(df: pd.DataFrame, horizon: int) -> pd.DataFrame:
    """Return one row of features per row of df, using past and present values only.

    Input must be the apply_quality_rules output, for its complete hourly grid.
    Raw values are used, with only those above MAX_PM25 masked: `pm25_clean`
    and `pm25_filled` depend on how long a run or a gap lasts, which is not
    known yet at forecast time. Missing values stay missing.
    """
    values = df["pm25"].where(df["pm25"] <= MAX_PM25)
    by_station = values.groupby(df["station"])
    target_time = df["datetime_utc"] + pd.Timedelta(hours=horizon)
    return pd.DataFrame(
        {
            "last": values,
            "lag_1": by_station.shift(1),
            "lag_2": by_station.shift(2),
            "mean_6h": by_station.transform(lambda s: s.rolling(6, min_periods=3).mean()),
            "mean_24h": by_station.transform(lambda s: s.rolling(24, min_periods=12).mean()),
            "same_hour_yesterday": by_station.shift(24 - horizon),
            "target_hour": target_time.dt.hour,
        }
    )
