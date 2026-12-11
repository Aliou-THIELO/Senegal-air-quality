"""Validation of one hourly PM2.5 measurement."""

from datetime import UTC, datetime

from pydantic import BaseModel, Field, field_validator


class HourlyMeasure(BaseModel):
    """One hourly PM2.5 value that passed schema validation.

    Guarantees: non-blank station name, timezone-aware timestamp
    converted to UTC, finite and non-negative PM2.5. Quality rules
    (masking, zeros, gap filling) are applied later, not here.
    """

    station: str = Field(min_length=1)
    sensor_id: int
    datetime_utc: datetime
    pm25: float = Field(ge=0, allow_inf_nan=False)

    @field_validator("datetime_utc")
    @classmethod
    def must_have_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("datetime without timezone")
        return value.astimezone(UTC)

    @field_validator("station")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("station name is blank")
        return value
