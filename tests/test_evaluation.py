import math

import pandas as pd
import pytest

from senegal_air_quality.evaluation import score


def test_score_uses_only_hours_with_a_target_and_a_forecast():
    nan = float("nan")
    target = pd.Series([1.0, 2.0, nan, 4.0])
    forecast = pd.Series([2.0, nan, 3.0, 7.0])

    result = score(target, forecast)

    assert result["n"] == 2
    assert result["mae"] == pytest.approx(2.0)
    assert result["rmse"] == pytest.approx(math.sqrt(5.0))
