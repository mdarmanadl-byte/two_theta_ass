from __future__ import annotations

import math


def is_in_stock(availability: object) -> bool | None:
    """Parse availability values into True/False, or None if unknown."""
    if availability is None:
        return None
    val = str(availability).strip().lower()
    if not val:
        return None
    if val in {"in_stock", "in stock", "instock", "available", "true", "1", "yes"}:
        return True
    if val in {
        "out_of_stock",
        "out of stock",
        "outofstock",
        "currently unavailable",
        "unavailable",
        "sold out",
        "sold_out",
        "false",
        "0",
        "no",
    }:
        return False
    return None


def compute_cheaper(
    status: str,
    price_a: float | None,
    price_b: float | None,
    availability_b: object,
    tolerance: float = 1e-6,
) -> str:
    """Return 'A', 'B', 'SAME', or '' for availability-aware price comparison."""
    if status != "MATCH":
        return ""
    if is_in_stock(availability_b) is not True:
        return ""
    if price_a is None or price_b is None:
        return ""
    if math.isnan(price_a) or math.isinf(price_a) or math.isnan(price_b) or math.isinf(price_b):
        return ""

    diff = price_a - price_b
    if abs(diff) <= tolerance:
        return "SAME"
    return "B" if price_b < price_a else "A"