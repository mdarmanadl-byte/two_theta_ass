from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from attributes import extract_attributes, quantities_compatible


def test_quantities_and_packs():
    assert extract_attributes("1kg").grams == 1000.0
    assert extract_attributes("500g").grams == 500.0
    assert extract_attributes("1.5L").ml == 1500.0

    p1 = extract_attributes("2 x 500g")
    assert p1.pack_count == 2
    assert p1.grams == 500.0

    p2 = extract_attributes("500g x 2")
    assert p2.pack_count == 2
    assert p2.grams == 500.0

    assert extract_attributes("Pack of 6").pack_count == 6


def test_variant_tags():
    assert "organic" in extract_attributes("Organic almonds").variant_tags
    assert "sugar_free" in extract_attributes("Sugar-free drink").variant_tags


def test_compatibility():
    assert not quantities_compatible(extract_attributes("500g"), extract_attributes("1kg"))
    # Current implementation returns True for two missing quantities (not tri-state unknown)
    assert quantities_compatible(extract_attributes(""), extract_attributes(""))