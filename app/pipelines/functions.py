"""Pre-defined pipeline functions.

This module contains developer-defined transformation functions
that can be selected in the UI to build data processing pipelines.

Each function must:
- Take a pandas DataFrame as input
- Return a pandas DataFrame as output
- Be decorated with @register(name, description)
"""

import pandas as pd

from app.pipelines.registry import register


@register("drop_nulls", "NULL値を含む行を削除する")
def drop_nulls(df: pd.DataFrame) -> pd.DataFrame:
    """Remove rows containing any NULL values."""
    return df.dropna()


@register("drop_duplicates", "重複行を削除する")
def drop_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Remove duplicate rows, keeping the first occurrence."""
    return df.drop_duplicates()


@register("strip_whitespace", "文字列カラムの前後の空白を削除する")
def strip_whitespace(df: pd.DataFrame) -> pd.DataFrame:
    """Strip leading and trailing whitespace from string columns."""
    result = df.copy()
    for col in result.select_dtypes(include=["object"]).columns:
        result[col] = result[col].str.strip()
    return result


@register("lowercase_columns", "カラム名を小文字に変換する")
def lowercase_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Convert all column names to lowercase."""
    result = df.copy()
    result.columns = result.columns.str.lower()
    return result


@register("fill_nulls_zero", "NULL値を0で埋める")
def fill_nulls_zero(df: pd.DataFrame) -> pd.DataFrame:
    """Fill NULL values with 0 for numeric columns."""
    result = df.copy()
    numeric_cols = result.select_dtypes(include=["number"]).columns
    result[numeric_cols] = result[numeric_cols].fillna(0)
    return result


@register("fill_nulls_empty", "NULL値を空文字で埋める")
def fill_nulls_empty(df: pd.DataFrame) -> pd.DataFrame:
    """Fill NULL values with empty string for string columns."""
    result = df.copy()
    string_cols = result.select_dtypes(include=["object"]).columns
    result[string_cols] = result[string_cols].fillna("")
    return result


@register("parse_datetime", "日付形式のカラムをdatetime型に変換する")
def parse_datetime(df: pd.DataFrame) -> pd.DataFrame:
    """Attempt to parse columns that look like dates into datetime type."""
    result = df.copy()
    for col in result.select_dtypes(include=["object"]).columns:
        try:
            parsed = pd.to_datetime(result[col], errors="coerce")
            # Only convert if most values were successfully parsed
            if parsed.notna().mean() > 0.5:
                result[col] = parsed
        except (ValueError, TypeError):
            continue
    return result


@register("reset_index", "インデックスをリセットする")
def reset_index(df: pd.DataFrame) -> pd.DataFrame:
    """Reset the DataFrame index to a sequential integer index."""
    return df.reset_index(drop=True)


@register("sort_by_first_column", "最初のカラムでソートする")
def sort_by_first_column(df: pd.DataFrame) -> pd.DataFrame:
    """Sort DataFrame by the first column in ascending order."""
    if len(df.columns) > 0:
        return df.sort_values(by=df.columns[0]).reset_index(drop=True)
    return df
