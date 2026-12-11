import math

import pandas as pd

from senegal_air_quality.quality import apply_quality_rules


def test_values_above_500_are_masked_but_raw_is_kept():
    df = pd.DataFrame({"pm25": [12.0, 500.0, 750.0]})

    result = apply_quality_rules(df)

    assert result["pm25"].tolist() == [12.0, 500.0, 750.0]
    assert result["pm25_clean"].iloc[:2].tolist() == [12.0, 500.0]
    assert math.isnan(result["pm25_clean"].iloc[2])


def test_exact_zeros_become_missing_but_small_values_are_kept():
    df = pd.DataFrame({"pm25": [0.0, 0.1, 8.0]})

    result = apply_quality_rules(df)

    assert math.isnan(result["pm25_clean"].iloc[0])
    assert result["pm25_clean"].iloc[1:].tolist() == [0.1, 8.0]
    assert result["pm25"].iloc[0] == 0.0


def _station(name, values):
    hours = pd.date_range("2026-12-01", periods=len(values), freq="h", tz="UTC")
    return pd.DataFrame({"station": name, "datetime_utc": hours, "pm25": values})


def test_short_gaps_filled_from_past_long_gaps_left_and_no_cross_station_leak():
    nan = float("nan")
    df = pd.concat(
        [
            _station("A", [10.0, nan, nan, nan, 20.0]),
            _station("B", [nan, 5.0, nan, nan, nan, nan, 7.0]),
        ],
        ignore_index=True,
    )

    result = apply_quality_rules(df)
    filled = result.groupby("station")["pm25_filled"].apply(list)

    assert filled["A"] == [10.0, 10.0, 10.0, 10.0, 20.0]
    assert math.isnan(filled["B"][0])
    assert filled["B"][1] == 5.0
    assert all(math.isnan(v) for v in filled["B"][2:6])
    assert filled["B"][6] == 7.0
