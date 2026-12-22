from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
from typing import Any

from attributes import ProductAttributes, extract_attributes, quantities_compatible
from normalize import normalize_text, tokenize

TIER_TOKENS: frozenset[str] = frozenset(
    {"premium", "select", "plus", "gold", "classic", "royal"}
)

CONFLICT_GROUPS: tuple[tuple[frozenset[str], frozenset[str]], ...] = (
    (frozenset({"organic"}), frozenset({"conventional", "non-organic", "nonorganic"})),
    (
        frozenset({"sugarfree", "sugar-free", "unsweetened", "zero", "diet"}),
        frozenset({"regular", "classic"}),
    ),
    (frozenset({"unsalted", "low-sodium", "less-sodium"}), frozenset({"salted"})),
    (frozenset({"roasted"}), frozenset({"raw", "unroasted"})),
    (frozenset({"brown"}), frozenset({"white", "polished"})),
)

EXCLUSIVE_FAMILIES: tuple[frozenset[str], ...] = (
    frozenset({"mint", "herbal"}),
    frozenset({"masala", "onion", "salted"}),
    frozenset({"moong", "toor", "tur"}),
    frozenset({"basmati", "sona"}),
    frozenset({"lemon", "lime"}),
    frozenset({"fruit", "nut"}),
)


@dataclass(frozen=True)
class MatchResult:
    b_id: str
    status: str  # "MATCH" | "REVIEW" | "NO_MATCH"
    score: float
    qty_compatible: bool


def _pick_field(row: dict[str, Any], candidates: tuple[str, ...]) -> str:
    lowered = {str(k).strip().lower(): v for k, v in row.items() if k is not None}
    for key in candidates:
        if key in lowered and lowered[key] is not None:
            return str(lowered[key]).strip()
    return ""


def typo_aware_overlap(a_tokens: set[str], b_tokens: set[str]) -> float:
    if not a_tokens or not b_tokens:
        return 0.0
    matched = 0.0
    for token_a in a_tokens:
        if token_a in b_tokens:
            matched += 1.0
        elif len(token_a) >= 5:
            best = max(
                (SequenceMatcher(None, token_a, token_b).ratio() for token_b in b_tokens),
                default=0.0,
            )
            if best >= 0.80:
                matched += 0.85
    union_size = len(a_tokens | b_tokens)
    return matched / union_size if union_size else 0.0


def has_variant_conflict(a_attr: ProductAttributes, b_attr: ProductAttributes) -> bool:
    for left, right in CONFLICT_GROUPS:
        if (a_attr.variant_tags & left and b_attr.variant_tags & right) or (
            a_attr.variant_tags & right and b_attr.variant_tags & left
        ):
            return True
    return False


def has_known_quantity(attr: ProductAttributes) -> bool:
    return (
        attr.grams is not None
        or attr.ml is not None
        or attr.pieces is not None
    )


def score_candidate(
    brand_tokens: set[str],
    a_tokens: set[str],
    a_attr: ProductAttributes,
    b_tokens: set[str],
    b_attr: ProductAttributes,
) -> tuple[float, bool, bool]:
    """Return (score, qty_ok, has_extra_tier)."""
    qty_ok = quantities_compatible(a_attr, b_attr)
    extra_tiers = (b_tokens - a_tokens) & TIER_TOKENS
    brand_ok = bool(brand_tokens and brand_tokens.issubset(b_tokens))

    sim = typo_aware_overlap(a_tokens, b_tokens)
    brand_adj = 0.15 if brand_ok else -0.20
    qty_adj = 0.15 if qty_ok else -0.25
    tier_adj = -0.20 if extra_tiers else 0.0

    score = max(0.0, min(1.0, sim + brand_adj + qty_adj + tier_adj + 0.10))
    return score, qty_ok, bool(extra_tiers)


def match_listing(
    a_row: dict[str, Any],
    b_rows: list[dict[str, Any]],
    match_threshold: float = 0.65,
    review_threshold: float = 0.45,
    ambiguity_margin: float = 0.08,
) -> MatchResult:
    brand_a = _pick_field(a_row, ("brand", "brand_name"))
    name_a = _pick_field(a_row, ("name", "title", "product_name"))
    size_a = _pick_field(a_row, ("size", "pack_size", "weight", "volume"))

    norm_a = normalize_text(f"{brand_a} {name_a} {size_a}")
    a_tokens = tokenize(norm_a)
    brand_tokens = tokenize(brand_a)
    a_attr = extract_attributes(brand_a, name_a, size_a)

    candidates: list[tuple[float, bool, bool, str]] = []

    for b_row in b_rows:
        b_id = _pick_field(b_row, ("b_id", "id", "listing_id", "sku"))
        title_b = _pick_field(b_row, ("title", "name", "product_name"))
        norm_b = normalize_text(title_b)
        b_tokens = tokenize(norm_b)
        b_attr = extract_attributes(title_b)

        if has_token_variant_conflict(a_attr, a_tokens, b_attr, b_tokens):
            continue
        if a_attr.pack_count != b_attr.pack_count:
            continue

        score, qty_ok, has_extra_tier = score_candidate(
            brand_tokens, a_tokens, a_attr, b_tokens, b_attr
        )
        candidates.append((score, qty_ok, has_extra_tier, b_id))

    if not candidates:
        return MatchResult(b_id="", status="NO_MATCH", score=0.0, qty_compatible=False)

    candidates.sort(key=lambda item: item[0], reverse=True)
    best_score, best_qty_ok, best_extra_tier, best_id = candidates[0]
    second_score = candidates[1][0] if len(candidates) > 1 else 0.0

    if best_score < review_threshold:
        return MatchResult(b_id="", status="NO_MATCH", score=best_score, qty_compatible=best_qty_ok)

    is_ambiguous = (
        len(candidates) > 1
        and (best_score - second_score) < ambiguity_margin
        and second_score >= review_threshold
    )
    both_missing_qty = not (has_known_quantity(a_attr) and has_known_quantity(b_attr))

    if (
        best_score >= match_threshold
        and best_qty_ok
        and not best_extra_tier
        and not is_ambiguous
        and not both_missing_qty):
        return MatchResult(b_id=best_id, status="MATCH", score=best_score, qty_compatible=True)

    return MatchResult(b_id=best_id, status="REVIEW", score=best_score, qty_compatible=best_qty_ok)


def _token_variant_tags(tokens: set[str]) -> set[str]:
    tags: set[str] = set()
    for left, right in CONFLICT_GROUPS:
        if tokens & left:
            tags.update(left)
        if tokens & right:
            tags.update(right)
    return tags




def has_token_variant_conflict(
    a_attr: ProductAttributes,
    a_tokens: set[str],
    b_attr: ProductAttributes,
    b_tokens: set[str],
) -> bool:
    if has_variant_conflict(a_attr, b_attr):
        return True
    for family in EXCLUSIVE_FAMILIES:
        a_hits = a_tokens & family
        b_hits = b_tokens & family
        if a_hits and b_hits and a_hits != b_hits:
            return True
    return False