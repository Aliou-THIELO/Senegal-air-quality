from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from senegal_air_quality.schemas import HourlyMeasure


def make(**overrides):
    base = {
        "station": "Test station",
        "sensor_id": 1,
        "datetime_utc": "2026-01-01T10:00:00+00:00",
        "pm25": 12.5,
    }
    base.update(overrides)
    return HourlyMeasure(**base)


def test_valid_measure_is_accepted():
    measure = make()
    assert measure.pm25 == 12.5
    assert measure.datetime_utc.tzinfo is not None


@pytest.mark.parametrize(
    "bad_fields",
    [
        {"pm25": -1.0},
        {"pm25": float("nan")},
        {"pm25": None},
        {"datetime_utc": "2026-01-01T10:00:00"},
        {"datetime_utc": None},
        {"station": ""},
        {"station": "   "},
        {"pm25": float("inf")},
    ],
)
def test_invalid_measure_is_rejected(bad_fields):
    with pytest.raises(ValidationError):
        make(**bad_fields)


def test_datetime_is_converted_to_utc():
    measure = make(datetime_utc="2026-01-01T12:00:00+02:00")
    assert measure.datetime_utc == datetime(2026, 1, 1, 10, 0, tzinfo=UTC)
