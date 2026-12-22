from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from matcher import match_listing
from pricing import compute_cheaper


def test_ambiguous_near_tie_routes_to_review():
    a = {"a_id": "A1", "brand": "FreshCo", "name": "Almonds", "size": "500 g"}
    b = [
        {"b_id": "B1", "title": "FreshCo Almonds 500g"},
        {"b_id": "B2", "title": "FreshCo Almonds 500g Roasted"},
    ]
    res = match_listing(a, b, match_threshold=0.50, ambiguity_margin=0.25)
    assert res.status == "REVIEW"


def test_multipack_vs_single_unit_trap():
    a = {"a_id": "A018", "brand": "Fizzo", "name": "Packaged Drinking Water", "size": "2 L"}
    b = [{"b_id": "B006", "title": "FIZZO PACKAGED DRINKING WATER 2000 ML (Pack of 2)"}]
    res = match_listing(a, b)
    assert res.status == "NO_MATCH"
    assert res.b_id == ""


def test_unit_alias_1000g_vs_1kg_and_mrp_pricing():
    a = {"a_id": "A026", "brand": "Kisanpur", "name": "Besan", "size": "1 kg", "price": 110.0}
    b = [{"b_id": "B038", "title": "Kisanpur Besan, 1000 g", "price": 117.5, "availability": "In stock"}]
    res = match_listing(a, b)
    assert res.status == "MATCH"
    assert res.b_id == "B038"
    assert compute_cheaper(res.status, 110.0, 117.5, "In stock") == "A"


def test_unavailable_item_never_emits_cheaper():
    a = {"a_id": "A032", "brand": "Krishna Valley", "name": "Toned Milk", "size": "1 L", "price": 50.0}
    b = [{"b_id": "B016", "title": "Krishna Valley Toned Milk | 1 Ltr", "price": None, "availability": "Currently unavailable"}]
    res = match_listing(a, b)
    assert compute_cheaper(res.status, 50.0, None, "Currently unavailable") == ""


def test_adversarial_unrelated_catalog_no_match():
    a = {"a_id": "A999", "brand": "Acme", "name": "Basmati Rice", "size": "5 kg"}
    b = [
        {"b_id": "B901", "title": "Acme Dishwash Liquid 500ml"},
        {"b_id": "B902", "title": "Acme Baby Diapers 20 pcs"},
    ]
    res = match_listing(a, b)
    assert res.status == "NO_MATCH"
    assert res.b_id == ""