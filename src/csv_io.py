from __future__ import annotations

import math
import re
from pathlib import Path

import pandas as pd

STORE_A_COLUMNS = {
    "a_id",
    "brand",
    "name",
    "size",
    "price",
}

STORE_B_COLUMNS = {
    "b_id",
    "title",
    "price",
    "availability",
}

_PRICE_RE = re.compile(r"[-+]?\d[\d,]*(?:\.\d+)?")


class InputValidationError(Exception):
    """Raised when input CSV files are invalid."""


def parse_price_value(raw: object) -> float | None:
    """Extract selling price from plain numbers, currency strings, or 'MRP ... | ...'."""
    if raw is None or pd.isna(raw):
        return None
    text = str(raw).strip()
    if not text:
        return None
    if "|" in text:
        text = text.split("|")[-1].strip()
    matches = _PRICE_RE.findall(text)
    if not matches:
        return None
    try:
        value = float(matches[-1].replace(",", ""))
    except ValueError:
        return None
    if math.isnan(value) or math.isinf(value) or value < 0:
        return None
    return value


def load_csv(path: str | Path) -> pd.DataFrame:
    """Load a CSV file with basic validation."""
    file_path = Path(path)

    if not file_path.exists():
        raise InputValidationError(f"File does not exist: {file_path}")

    if not file_path.is_file():
        raise InputValidationError(f"Not a file: {file_path}")

    if file_path.suffix.lower() != ".csv":
        raise InputValidationError(f"Expected a CSV file: {file_path}")

    try:
        df = pd.read_csv(file_path, dtype=str, encoding="utf-8-sig")
    except (pd.errors.ParserError, UnicodeDecodeError, OSError) as exc:
        raise InputValidationError(f"Could not read CSV {file_path}: {exc}") from exc

    if df.empty:
        raise InputValidationError(f"CSV is empty: {file_path}")

    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()

    if df.columns.duplicated().any():
        raise InputValidationError(f"Duplicate column names in {file_path}")

    return df


def validate_columns(
    df: pd.DataFrame,
    required_columns: set[str],
    filename: str,
) -> None:
    """Check whether required columns exist."""
    missing = required_columns - set(df.columns)
    if missing:
        raise InputValidationError(
            f"{filename} is missing columns: {sorted(missing)}"
        )


def validate_ids(
    df: pd.DataFrame,
    id_column: str,
    filename: str,
) -> pd.Series:
    """Validate IDs for missing/duplicate values and return stripped IDs."""
    ids = df[id_column].fillna("").str.strip()

    if ids.eq("").any():
        raise InputValidationError(f"{filename} contains missing IDs")

    if ids.duplicated().any():
        raise InputValidationError(f"{filename} contains duplicate IDs")

    return ids


def validate_store_a(
    df: pd.DataFrame,
    filename: str = "store_a.csv",
) -> pd.DataFrame:
    """Validate and normalize Store A listings."""
    validate_columns(df, STORE_A_COLUMNS, filename)
    out = df.copy()
    out["a_id"] = validate_ids(out, "a_id", filename)

    for column in ["brand", "name", "size"]:
        values = out[column].fillna("").str.strip()
        if values.eq("").any():
            raise InputValidationError(
                f"{filename} contains missing values in column: {column}"
            )
        out[column] = values

    raw_prices = out["price"].fillna("").str.strip()
    if raw_prices.eq("").any():
        raise InputValidationError(
            f"{filename} contains missing values in column: price"
        )

    parsed_prices = raw_prices.map(parse_price_value)
    if parsed_prices.isna().any():
        raise InputValidationError(f"{filename} contains invalid prices")

    out["price"] = parsed_prices.astype(float)
    return out


def validate_store_b(
    df: pd.DataFrame,
    filename: str = "store_b.csv",
) -> pd.DataFrame:
    """Validate and normalize Store B listings (allows missing price when unavailable)."""
    validate_columns(df, STORE_B_COLUMNS, filename)
    out = df.copy()
    out["b_id"] = validate_ids(out, "b_id", filename)

    for column in ["title", "availability"]:
        values = out[column].fillna("").str.strip()
        if values.eq("").any():
            raise InputValidationError(
                f"{filename} contains missing values in column: {column}"
            )
        out[column] = values

    raw_prices = out["price"].fillna("").str.strip()
    parsed_prices = raw_prices.map(
        lambda v: None if v == "" else parse_price_value(v)
    )

    invalid_price_mask = raw_prices.ne("") & parsed_prices.isna()
    if invalid_price_mask.any():
        raise InputValidationError(f"{filename} contains invalid prices")

    out["price"] = parsed_prices
    return out


def load_and_validate(
    store_a_path: str | Path,
    store_b_path: str | Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load and validate both store CSV files."""
    a_path = Path(store_a_path)
    b_path = Path(store_b_path)

    store_a = load_csv(a_path)
    store_b = load_csv(b_path)

    validated_a = validate_store_a(store_a, filename=a_path.name)
    validated_b = validate_store_b(store_b, filename=b_path.name)

    return validated_a, validated_b