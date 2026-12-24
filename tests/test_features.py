import pandas as pd
import pytest

from senegal_air_quality.features import make_features
from senegal_air_quality.quality import apply_quality_rules


def _station(name, values):
    hours = pd.date_range("2026-12-01", periods=len(values), freq="h", tz="UTC")
    return pd.DataFrame({"station": name, "datetime_utc": hours, "pm25": values})


def test_features_describe_recent_values_and_the_target_hour():
    counting = [float(i) for i in range(1, 31)]
    df = pd.concat([_station("A", counting), _station("B", [50.0] * 30)], ignore_index=True)

    result = make_features(apply_quality_rules(df), horizon=3)

    assert result.loc[26].to_dict() == {
        "last": 27.0,
        "lag_1": 26.0,
        "lag_2": 25.0,
        "mean_6h": pytest.approx(24.5),
        "mean_24h": pytest.approx(15.5),
        "same_hour_yesterday": 6.0,
        "target_hour": 5,
    }
    first_of_b = result.loc[30]
    assert first_of_b["last"] == 50.0
    assert first_of_b.drop(["last", "target_hour"]).isna().all()


def test_features_never_change_when_later_values_arrive():
    df = _station("A", [5.0] * 30 + [0.0] * 40)

    full = make_features(apply_quality_rules(df), horizon=6)
    cut = make_features(apply_quality_rules(df.iloc[:40]), horizon=6)

    pd.testing.assert_frame_equal(full.iloc[:40], cut)
