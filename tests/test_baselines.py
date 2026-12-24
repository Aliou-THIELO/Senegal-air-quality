import math

import pandas as pd

from senegal_air_quality.baselines import hourly_profile, persistence
from senegal_air_quality.quality import apply_quality_rules


def _station(name, values):
    hours = pd.date_range("2026-12-01", periods=len(values), freq="h", tz="UTC")
    return pd.DataFrame({"station": name, "datetime_utc": hours, "pm25": values})


def test_persistence_repeats_the_last_value_known_for_at_most_3_hours():
    nan = float("nan")
    df = pd.concat(
        [_station("A", [10.0, nan, nan, nan, nan, 20.0]), _station("B", [nan, 5.0])],
        ignore_index=True,
    )

    result = apply_quality_rules(df)
    forecast = persistence(result).groupby(result["station"]).apply(list)

    assert forecast["A"][:4] == [10.0, 10.0, 10.0, 10.0]
    assert math.isnan(forecast["A"][4])
    assert forecast["A"][5] == 20.0
    assert math.isnan(forecast["B"][0])
    assert forecast["B"][1] == 5.0


def test_persistence_does_not_depend_on_later_values():
    nan = float("nan")
    df = _station("A", [10.0, nan, nan, nan, nan, 20.0])

    full = persistence(apply_quality_rules(df))
    cut = persistence(apply_quality_rules(df.iloc[:3]))

    assert full.iloc[:3].tolist() == cut.tolist()


def test_hourly_profile_is_the_training_median_at_the_target_hour():
    day = [float(hour) for hour in range(24)]
    df = pd.concat(
        [
            _station("A", day + [v + 2 for v in day] + [400.0] * 24),
            _station("B", [50.0] * 72),
        ],
        ignore_index=True,
    )
    train_end = pd.Timestamp("2026-12-03", tz="UTC")

    result = apply_quality_rules(df)
    forecast = hourly_profile(result, horizon=3, train_end=train_end)
    forecast = forecast.groupby(result["station"]).apply(list)

    assert forecast["A"][48] == 4.0
    assert forecast["A"][48 + 22] == 2.0
    assert set(forecast["B"]) == {50.0}


def test_hourly_profile_has_no_forecast_for_a_station_without_training_data():
    df = _station("A", [1.0, 2.0, 3.0])
    train_end = pd.Timestamp("2026-12-01", tz="UTC")

    forecast = hourly_profile(apply_quality_rules(df), horizon=1, train_end=train_end)

    assert len(forecast) == 3
    assert forecast.isna().all()
