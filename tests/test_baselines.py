import math

import pandas as pd

from senegal_air_quality.baselines import persistence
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
