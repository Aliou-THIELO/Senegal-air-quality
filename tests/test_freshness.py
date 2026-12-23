from datetime import UTC, datetime

import pandas as pd

from senegal_air_quality.freshness import stale_stations


def test_old_or_missing_stations_are_stale():
    now = datetime(2026, 12, 23, 14, tzinfo=UTC)
    fresh = datetime(2026, 12, 23, 12, tzinfo=UTC)
    old = datetime(2026, 12, 22, 8, tzinfo=UTC)
    measures = pd.DataFrame({"station": ["A", "B", "B"], "datetime_utc": [fresh, old, old]})

    result = stale_stations(measures, ["A", "B", "C"], now)

    assert result == {"B": old, "C": None}
