import math

import pandas as pd

from senegal_air_quality.quality import apply_quality_rules, quality_report


def test_values_above_500_are_masked_but_raw_is_kept():
    df = pd.DataFrame({"pm25": [12.0, 500.0, 750.0]})

    result = apply_quality_rules(df)

    assert result["pm25"].tolist() == [12.0, 500.0, 750.0]
    assert result["pm25_clean"].iloc[:2].tolist() == [12.0, 500.0]
    assert math.isnan(result["pm25_clean"].iloc[2])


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


def test_missing_hour_rows_are_added_then_short_gaps_filled():
    hours = pd.to_datetime(
        ["2026-12-01T00:00Z", "2026-12-01T01:00Z", "2026-12-01T04:00Z"], utc=True
    )
    df = pd.DataFrame({"station": "A", "datetime_utc": hours, "pm25": [10.0, 11.0, 20.0]})

    result = apply_quality_rules(df)

    assert len(result) == 5
    assert result["datetime_utc"].diff().dropna().eq(pd.Timedelta("1h")).all()
    assert math.isnan(result["pm25"].iloc[2])
    assert result["pm25_filled"].tolist() == [10.0, 11.0, 11.0, 11.0, 20.0]


def test_quality_report_counts_per_station():

    nan = float("nan")
    df = pd.concat(
        [
            _station("A", [10.0, 0.0, 600.0, 12.0, nan, nan, nan, nan, 9.0]),
            _station("B", [5.0, 6.0]),
        ],
        ignore_index=True,
    )

    report = quality_report(apply_quality_rules(df))

    assert report.loc["A"].to_dict() == {
        "hours": 9,
        "measured": 5,
        "zeros": 1,
        "zeros_masked": 0,
        "above_max": 1,
        "filled": 1,
        "still_missing": 4,
    }
    assert report.loc["B", "measured"] == 2
    assert report.loc["B", "still_missing"] == 0


def test_zeros_are_masked_only_from_24_in_a_row():
    nan = float("nan")
    df = pd.concat(
        [
            _station("23 zeros", [5.0] + [0.0] * 23 + [6.0]),
            _station("24 zeros", [5.0] + [0.0] * 24 + [6.0]),
            _station("24 zeros with a missing hour", [0.0] * 12 + [nan] + [0.0] * 12),
            _station("other station", [0.0] * 12),
        ],
        ignore_index=True,
    )

    result = apply_quality_rules(df)
    kept_zeros = result["pm25_clean"].eq(0).groupby(result["station"]).sum()

    assert kept_zeros.to_dict() == {
        "23 zeros": 23,
        "24 zeros": 0,
        "24 zeros with a missing hour": 0,
        "other station": 12,
    }
    assert result["pm25"].eq(0).sum() == 23 + 24 + 24 + 12
