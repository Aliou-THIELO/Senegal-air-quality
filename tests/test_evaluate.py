import pandas as pd

from senegal_air_quality.evaluate import main, validation_scores
from senegal_air_quality.storage import write_table


def _measures():
    hours = pd.date_range("2026-09-20", "2026-11-05", freq="h", tz="UTC", inclusive="left")
    values = 10.0 + hours.hour
    names = ["Thiès, Lycée Malick sy", "Lycée Ahoune Sane de Bignona"]
    parts = [pd.DataFrame({"station": n, "datetime_utc": hours, "pm25": values}) for n in names]
    return pd.concat(parts, ignore_index=True)


def test_validation_scores_cover_october_by_horizon_and_group():
    result = validation_scores(_measures())

    assert len(result) == 3 * 2 * 2
    assert set(result["horizon"]) == {1, 3, 6}
    assert set(result["group"]) == {"without Bignona", "Bignona"}
    assert result.loc[result["horizon"] == 6, "n"].unique().tolist() == [31 * 24 - 6]
    assert result.loc[result["forecast"] == "profile", "mae"].eq(0).all()


def test_validation_scores_never_use_the_test_period():
    measures = _measures()
    test_start = pd.Timestamp("2026-11-01", tz="UTC")
    last_hours = measures["datetime_utc"].between(
        test_start - pd.Timedelta(hours=12), test_start, inclusive="left"
    )
    measures.loc[last_hours, "pm25"] = 0.0
    changed = measures.copy()
    changed.loc[changed["datetime_utc"] >= test_start, "pm25"] = 0.0

    pd.testing.assert_frame_equal(validation_scores(measures), validation_scores(changed))


def test_main_prints_the_scores_of_the_stored_measures(tmp_path, capsys):
    write_table(_measures(), tmp_path, "measures")

    main(["--root", str(tmp_path)])

    output = capsys.readouterr().out
    assert "persistence" in output
    assert "profile" in output
