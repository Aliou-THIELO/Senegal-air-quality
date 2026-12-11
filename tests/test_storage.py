import pandas as pd
import pytest

from senegal_air_quality.storage import read_table, write_table


def test_parquet_round_trip_keeps_values_and_utc(tmp_path):
    df = pd.DataFrame(
        {
            "station": ["Dakar Plateau", "Thiès"],
            "sensor_id": [101, 202],
            "datetime_utc": pd.to_datetime(
                ["2026-12-01T10:00:00Z", "2026-12-01T11:00:00Z"], utc=True
            ),
            "pm25": [35.5, 12.0],
        }
    )

    write_table(df, root=tmp_path, name="measures")
    result = read_table(root=tmp_path, name="measures")

    pd.testing.assert_frame_equal(result, df)
    assert str(result["datetime_utc"].dt.tz) == "UTC"


def test_write_creates_missing_nested_root(tmp_path):
    root = tmp_path / "data" / "raw"
    df = pd.DataFrame({"pm25": [1.0]})

    write_table(df, root=root, name="measures")

    assert (root / "measures.parquet").exists()


def test_read_missing_table_raises_clear_error(tmp_path):

    with pytest.raises(FileNotFoundError):
        read_table(root=tmp_path, name="does_not_exist")
