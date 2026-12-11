import math

import pandas as pd

from senegal_air_quality.quality import apply_quality_rules


def test_values_above_500_are_masked_but_raw_is_kept():
    df = pd.DataFrame({"pm25": [12.0, 500.0, 750.0]})

    result = apply_quality_rules(df)

    assert result["pm25"].tolist() == [12.0, 500.0, 750.0]
    assert result["pm25_clean"].iloc[:2].tolist() == [12.0, 500.0]
    assert math.isnan(result["pm25_clean"].iloc[2])
