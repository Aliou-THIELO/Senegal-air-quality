import math

import pandas as pd

from senegal_air_quality.quality import apply_quality_rules
from senegal_air_quality.targets import add_targets


def _station(name, values):
    hours = pd.date_range("2026-12-01", periods=len(values), freq="h", tz="UTC")
    return pd.DataFrame({"station": name, "datetime_utc": hours, "pm25": values})


def test_target_is_the_value_h_hours_later_in_the_same_station():
    df = pd.concat(
        [_station("A", [1.0, 2.0, 3.0, 4.0]), _station("B", [10.0, 20.0, 30.0, 40.0])],
        ignore_index=True,
    )

    result = add_targets(apply_quality_rules(df), horizons=(1, 3))

    a = result[result["station"] == "A"]
    assert a["target_1h"].iloc[:3].tolist() == [2.0, 3.0, 4.0]
    assert math.isnan(a["target_1h"].iloc[3])
    assert a["target_3h"].iloc[0] == 4.0
    assert a["target_3h"].iloc[1:].isna().all()


def test_target_is_never_a_filled_value():
    df = _station("A", [1.0, 2.0, 3.0, 4.0]).drop(index=2)

    result = add_targets(apply_quality_rules(df), horizons=(1,))

    assert result["pm25_filled"].iloc[2] == 2.0
    assert math.isnan(result["target_1h"].iloc[1])
    assert result["target_1h"].iloc[2] == 4.0
