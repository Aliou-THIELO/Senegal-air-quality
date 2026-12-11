"""Quality rules applied after validation. Raw values are never modified."""

import pandas as pd

MAX_PM25 = 500.0


def apply_quality_rules(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df with a `pm25_clean` column next to raw `pm25`."""
    result = df.copy()
    result["pm25_clean"] = result["pm25"].where(result["pm25"] <= MAX_PM25)
    return result
