from pathlib import Path
import sys
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from normalize import normalize_text, tokenize


def test_normalize_empty_and_none():
    assert normalize_text(None) == ""
    assert normalize_text("") == ""
    assert tokenize(None) == set()
    assert tokenize("") == set()


def test_unit_aliases_and_qty_joining():
    assert normalize_text("1 kg") == "1kg"
    assert normalize_text("500 gms") == "500g"
    assert normalize_text("1 Ltr") == "1l"
    assert normalize_text("200 ML") == "200ml"
    assert normalize_text("20N") == "20pc"
    assert normalize_text("20 pcs") == "20pc"


def test_typo_fixes_and_ampersand():
    assert normalize_text("Crispo Poato Chips - Cream & Onion") == "crispo potato chips - cream and onion"
    assert normalize_text("Masalawala Chilli Pwdr") == "masalawala chilli powder"
    assert normalize_text("Whle Wheat Atta") == "whole wheat atta"
    assert normalize_text("Fresho Basmatti Rice") == "fresho basmati rice"


def test_unicode_nfkc_and_whitespace():
    assert normalize_text("  Ｆｒｅｓｈｏ\u00a0\u00a01000\u00a0gm  ") == "fresho 1000g"


def test_tokenize_removes_stopwords_and_keeps_digits():
    tokens = tokenize("Godavari Dairy Curd & MRP 200 g")
    assert "godavari" in tokens
    assert "curd" in tokens
    assert "dairy" not in tokens
    assert "mrp" not in tokens
    assert "and" not in tokens