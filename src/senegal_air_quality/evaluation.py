"""Forecast scores."""

import pandas as pd


def score(target: pd.Series, forecast: pd.Series) -> dict[str, float]:
    """Return n, MAE, RMSE and bias over the hours where both values are known.

    A negative bias means that the forecast is too low on average.
    """
    error = (forecast - target).dropna()
    return {
        "n": len(error),
        "mae": float(error.abs().mean()),
        "rmse": float((error**2).mean() ** 0.5),
        "bias": float(error.mean()),
    }


def compare(
    df: pd.DataFrame,
    forecasts: pd.DataFrame,
    horizon: int,
    start: pd.Timestamp,
    end: pd.Timestamp,
) -> pd.DataFrame:
    """Score every column of forecasts on exactly the same hours.

    An hour counts only if the target and all forecasts are known, if the
    forecast is made from start on, and if the target hour is before end.
    """
    target = df[f"target_{horizon}h"]
    target_time = df["datetime_utc"] + pd.Timedelta(hours=horizon)
    in_period = (df["datetime_utc"] >= start) & (target_time < end)
    keep = in_period & target.notna() & forecasts.notna().all(axis=1)
    scores = {name: score(target[keep], forecasts.loc[keep, name]) for name in forecasts}
    return pd.DataFrame.from_dict(scores, orient="index")
