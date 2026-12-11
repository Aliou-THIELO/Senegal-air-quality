"""Quality rules applied after validation. Raw values are never modified."""

import pandas as pd

MAX_PM25 = 500.0


def apply_quality_rules(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df with a `pm25_clean` column next to raw `pm25`.

    Rules: values above MAX_PM25 are masked; exact zeros are treated as
    missing (suspected sensor faults).
    """
    result = df.copy()
    pm25 = result["pm25"]
    keep = (pm25 <= MAX_PM25) & (pm25 != 0)
    result["pm25_clean"] = pm25.where(keep)
    return result
