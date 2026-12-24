import math

import pandas as pd
import pytest

from senegal_air_quality.evaluation import compare, score


def test_score_uses_only_hours_with_a_target_and_a_forecast():
    nan = float("nan")
    target = pd.Series([1.0, 2.0, nan, 4.0])
    forecast = pd.Series([2.0, nan, 3.0, 7.0])

    result = score(target, forecast)

    assert result["n"] == 2
    assert result["mae"] == pytest.approx(2.0)
    assert result["rmse"] == pytest.approx(math.sqrt(5.0))


def test_score_gives_the_direction_of_the_error():
    target = pd.Series([10.0, 10.0])

    assert score(target, pd.Series([7.0, 9.0]))["bias"] == pytest.approx(-2.0)


def test_compare_scores_all_forecasts_on_the_same_hours_of_the_period():
    nan = float("nan")
    hours = pd.date_range("2026-10-01", periods=6, freq="h", tz="UTC")
    df = pd.DataFrame({"datetime_utc": hours, "target_1h": [1.0, 2.0, 3.0, 4.0, 5.0, nan]})
    forecasts = pd.DataFrame(
        {"a": [99.0, 3.0, 4.0, 5.0, 99.0, 99.0], "b": [99.0, 0.0, nan, 2.0, 99.0, 99.0]}
    )

    result = compare(df, forecasts, horizon=1, start=hours[1], end=hours[5])

    assert result.loc["a"].to_dict() == {"n": 2, "mae": 1.0, "rmse": 1.0, "bias": 1.0}
    assert result.loc["b"].to_dict() == {"n": 2, "mae": 2.0, "rmse": 2.0, "bias": -2.0}
