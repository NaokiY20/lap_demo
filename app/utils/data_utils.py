"""Data utility functions for reading and writing data files."""

from pathlib import Path

import pandas as pd


def read_csv(file_path: str | Path) -> pd.DataFrame:
    """Read a CSV file into a DataFrame.

    Args:
        file_path: Path to the CSV file

    Returns:
        DataFrame containing the CSV data
    """
    return pd.read_csv(file_path)


def read_parquet(file_path: str | Path) -> pd.DataFrame:
    """Read a Parquet file into a DataFrame.

    Args:
        file_path: Path to the Parquet file

    Returns:
        DataFrame containing the Parquet data

    Raises:
        FileNotFoundError: If the file does not exist
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Parquet file not found: {file_path}")
    return pd.read_parquet(path)


def write_parquet(df: pd.DataFrame, file_path: str | Path) -> None:
    """Write a DataFrame to a Parquet file.

    Args:
        df: DataFrame to write
        file_path: Path to write the Parquet file
    """
    path = Path(file_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(path, index=False)
