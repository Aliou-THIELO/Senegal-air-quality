"""Forecast scores."""

import pandas as pd


def score(target: pd.Series, forecast: pd.Series) -> dict[str, float]:
    """Return n, MAE and RMSE over the hours where both values are known."""
    error = (forecast - target).dropna()
    return {
        "n": len(error),
        "mae": float(error.abs().mean()),
        "rmse": float((error**2).mean() ** 0.5),
    }
