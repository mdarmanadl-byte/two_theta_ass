from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from attributes import extract_attributes
from matcher import has_variant_conflict, match_listing


def test_exact_match_with_unit_normalization():
    a = {"a_id": "A002", "brand": "Brew House", "name": "Instant Coffee", "size": "50 g"}
    b = [{"b_id": "B009", "title": "Brew House Instant Coffee 50g"}]
    res = match_listing(a, b)
    assert res.status == "MATCH"
    assert res.b_id == "B009"
    assert res.qty_compatible is True


def test_pack_count_mismatch_blocked():
    a = {"a_id": "A016", "brand": "Deccan Gold", "name": "Toor Dal", "size": "1 kg"}
    b = [{"b_id": "B037", "title": "Deccan Gold Toor Dal 1 KG x 2"}]
    res = match_listing(a, b)
    assert res.status == "NO_MATCH"
    assert res.b_id == ""


def test_variant_conflict_blocked():
    a_attr = extract_attributes("Organic almonds")
    b_attr = extract_attributes("Conventional almonds")
    assert has_variant_conflict(a_attr, b_attr) is True

    a = {"a_id": "A1", "brand": "Nature", "name": "Organic Honey", "size": "500 g"}
    b = [{"b_id": "B1", "title": "Nature Conventional Honey 500g"}]
    res = match_listing(a, b)
    assert res.status == "NO_MATCH"


def test_tier_modifier_routes_to_review():
    a = {"a_id": "A011", "brand": "Crispo", "name": "Potato Chips - Magic Masala", "size": "52 g"}
    b = [{"b_id": "B049", "title": "CRISPO PLUS POTATO CHIPS MAGIC MASALA 52 GM"}]
    res = match_listing(a, b)
    assert res.status == "REVIEW"
    assert res.b_id == "B049"


def test_missing_quantity_does_not_auto_match():
    a = {"a_id": "A1", "brand": "BrandX", "name": "Mystery Item", "size": ""}
    b = [{"b_id": "B1", "title": "BrandX Mystery Item"}]
    res = match_listing(a, b)
    assert res.status != "MATCH"


def test_empty_candidates_returns_no_match():
    a = {"a_id": "A1", "brand": "BrandX", "name": "Item", "size": "100 g"}
    res = match_listing(a, [])
    assert res.status == "NO_MATCH"
    assert res.b_id == ""