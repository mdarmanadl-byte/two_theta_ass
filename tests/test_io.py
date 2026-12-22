
import pandas as pd
import pytest

from src.csv_io import (
    InputValidationError,
    validate_store_a,
    validate_store_b,
)


def test_valid_store_a():

    df = pd.DataFrame({
        "a_id": ["A001"],
        "brand": ["Amul"],
        "name": ["Milk"],
        "size": ["500 ml"],
        "price": ["30"],
    })

    validate_store_a(df)


def test_duplicate_ids_rejected():

    df = pd.DataFrame({
        "a_id": ["A001", "A001"],
        "brand": ["Amul", "Amul"],
        "name": ["Milk", "Milk"],
        "size": ["500 ml", "500 ml"],
        "price": ["30", "30"],
    })

    with pytest.raises(InputValidationError):
        validate_store_a(df)


def test_invalid_price_rejected():

    df = pd.DataFrame({
        "a_id": ["A001"],
        "brand": ["Amul"],
        "name": ["Milk"],
        "size": ["500 ml"],
        "price": ["invalid"],
    })

    with pytest.raises(InputValidationError):
        validate_store_a(df)
