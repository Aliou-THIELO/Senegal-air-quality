"""Score the forecasts on the validation period: python -m senegal_air_quality.evaluate"""

import argparse
import os
from collections.abc import Sequence

import pandas as pd

from senegal_air_quality.baselines import hourly_profile, persistence
from senegal_air_quality.evaluation import compare
from senegal_air_quality.quality import apply_quality_rules
from senegal_air_quality.storage import read_table
from senegal_air_quality.targets import HORIZONS, add_targets

VALIDATION_START = pd.Timestamp("2026-10-01", tz="UTC")
TEST_START = pd.Timestamp("2026-11-01", tz="UTC")


def validation_scores(measures: pd.DataFrame) -> pd.DataFrame:
    """Compare the baselines on October 2026, after training on earlier data.

    Measures from TEST_START on are dropped first, so the test period cannot
    influence any choice. Bignona is scored apart: its sensor was failing in
    October and its extreme values would dominate the RMSE.
    """
    before_test = measures[measures["datetime_utc"] < TEST_START]
    df = add_targets(apply_quality_rules(before_test))
    is_bignona = df["station"].str.contains("Bignona")
    parts = []
    for horizon in HORIZONS:
        forecasts = pd.DataFrame(
            {
                "persistence": persistence(df),
                "profile": hourly_profile(df, horizon, VALIDATION_START),
            }
        )
        for group, rows in [("without Bignona", ~is_bignona), ("Bignona", is_bignona)]:
            scores = compare(df[rows], forecasts[rows], horizon, VALIDATION_START, TEST_START)
            scores = scores.rename_axis("forecast").reset_index()
            scores.insert(0, "group", group)
            scores.insert(0, "horizon", horizon)
            parts.append(scores)
    return pd.concat(parts, ignore_index=True)


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=os.environ.get("DATA_ROOT", "data"))
    args = parser.parse_args(argv)
    scores = validation_scores(read_table(args.root, "measures"))
    print("Validation scores, October 2026 (µg/m³)")
    print(scores.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
