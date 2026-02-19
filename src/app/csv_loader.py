"""CSV loading utilities."""

from pathlib import Path

import pandas as pd


def load_csv(file_path: str) -> pd.DataFrame:
    """Load a CSV file into a DataFrame.

    Validates that the file exists and is non-empty. Column names are stripped
    of leading/trailing whitespace. No normalization is applied.

    Args:
        file_path: Path to the CSV file.

    Returns:
        Cleaned DataFrame with stripped column names.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file is empty (no rows or no columns).
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {file_path}")
    if not path.is_file():
        raise ValueError(f"Path is not a file: {file_path}")

    df = pd.read_csv(path)
    if df.empty:
        raise ValueError(f"CSV file is empty: {file_path}")

    df.columns = df.columns.str.strip()
    return df
