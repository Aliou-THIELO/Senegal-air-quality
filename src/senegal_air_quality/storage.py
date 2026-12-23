"""Read and write tables as Parquet files under one configurable root."""

from pathlib import Path

import pandas as pd


def _table_path(root: str | Path, name: str) -> str:
    return f"{str(root).rstrip('/')}/{name}.parquet"


def write_table(df: pd.DataFrame, root: str | Path, name: str) -> str:
    """Write df to <root>/<name>.parquet and return the path.

    Local files are written next to the target, then renamed, so that a failed
    write never damages the previous table.
    """
    path = _table_path(root, name)
    if "://" in str(root):
        df.to_parquet(path, engine="pyarrow", index=False)
        return path
    Path(root).mkdir(parents=True, exist_ok=True)
    temporary = f"{path}.tmp"
    df.to_parquet(temporary, engine="pyarrow", index=False)
    Path(temporary).replace(path)
    return path


def read_table(root: str | Path, name: str) -> pd.DataFrame:
    """Read <root>/<name>.parquet back into a DataFrame."""
    return pd.read_parquet(_table_path(root, name), engine="pyarrow")
