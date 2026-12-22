from __future__ import annotations

import re
from dataclasses import dataclass

from normalize import normalize_text  # or `from .normalize import normalize_text` if using package imports

_QTY_RE = re.compile(r"\b(\d+(?:\.\d+)?)(kg|g|mg|l|ml|pc)\b")

_PACK_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(?:pack|combo|set)\s*(?:of\s*)?(\d+)\b"),
    re.compile(r"\b\d+(?:\.\d+)?(?:kg|g|mg|l|ml|pc)?\s*x\s*(\d+)\b"),
    re.compile(r"\b(\d+)\s*x\s*\d+(?:\.\d+)?(?:kg|g|mg|l|ml|pc)?\b"),
)

_VARIANT_TAGS: dict[str, frozenset[str]] = {
    "organic": frozenset({"organic"}),
    "conventional": frozenset({"conventional", "non-organic", "nonorganic"}),
    "sugar_free": frozenset({"sugarfree", "sugar-free", "unsweetened", "zero", "diet"}),
    "salted": frozenset({"salted"}),
    "unsalted": frozenset({"unsalted", "low-sodium", "less-sodium"}),
    "roasted": frozenset({"roasted"}),
    "raw": frozenset({"raw", "unroasted"}),
    "brown": frozenset({"brown"}),
    "white": frozenset({"white", "polished"}),
}


@dataclass(frozen=True)
class ProductAttributes:
    grams: float | None
    ml: float | None
    pieces: float | None
    pack_count: int
    variant_tags: frozenset[str]


def extract_quantities(text: str | None) -> tuple[float | None, float | None, float | None]:
    """Extract normalized base quantities: (grams, ml, pieces)."""
    norm = normalize_text(text)
    if not norm:
        return None, None, None

    grams: list[float] = []
    mls: list[float] = []
    pieces: list[float] = []

    for num_str, unit in _QTY_RE.findall(norm):
        val = float(num_str)
        if unit == "kg":
            grams.append(val * 1000.0)
        elif unit == "g":
            grams.append(val)
        elif unit == "mg":
            grams.append(val / 1000.0)
        elif unit == "l":
            mls.append(val * 1000.0)
        elif unit == "ml":
            mls.append(val)
        elif unit == "pc":
            pieces.append(val)

    return (
        max(grams) if grams else None,
        max(mls) if mls else None,
        max(pieces) if pieces else None,
    )


def extract_pack_count(text: str | None) -> int:
    """Extract multipack/combo count; defaults to 1 for single-unit listings."""
    norm = normalize_text(text)
    if not norm:
        return 1

    counts: list[int] = []
    for pattern in _PACK_PATTERNS:
        for match in pattern.findall(norm):
            val = int(match)
            if val > 0:
                counts.append(val)

    return max(counts) if counts else 1


def extract_variant_tags(text: str | None) -> frozenset[str]:
    """Extract canonical modifier tags from normalized tokens."""
    norm = normalize_text(text)
    if not norm:
        return frozenset()

    tokens = set(norm.split())
    tags = {
        canonical
        for canonical, keywords in _VARIANT_TAGS.items()
        if tokens & keywords
    }
    return frozenset(tags)


def extract_attributes(*parts: str | None) -> ProductAttributes:
    """Build a ProductAttributes summary across one or more text fields."""
    combined = " ".join(p.strip() for p in parts if p and str(p).strip())
    grams, ml, pieces = extract_quantities(combined)
    return ProductAttributes(
        grams=grams,
        ml=ml,
        pieces=pieces,
        pack_count=extract_pack_count(combined),
        variant_tags=extract_variant_tags(combined),
    )


def quantities_compatible(
    a: ProductAttributes,
    b: ProductAttributes,
    rel_tol: float = 0.02,
) -> bool:
    """Check whether pack counts and base units match within tolerance."""
    if a.pack_count != b.pack_count:
        return False

    if a.grams is not None and b.grams is not None:
        denom = max(a.grams, b.grams)
        return denom > 0 and abs(a.grams - b.grams) / denom <= rel_tol

    if a.ml is not None and b.ml is not None:
        denom = max(a.ml, b.ml)
        return denom > 0 and abs(a.ml - b.ml) / denom <= rel_tol

    if a.pieces is not None and b.pieces is not None:
        return abs(a.pieces - b.pieces) <= 1e-9

    # Reject partial measurement overlap (e.g., one has grams and the other has None)
    if (
        (a.grams is not None) != (b.grams is not None)
        or (a.ml is not None) != (b.ml is not None)
        or (a.pieces is not None) != (b.pieces is not None)
    ):
        return False

    return True