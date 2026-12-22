from __future__ import annotations

import re
import unicodedata

UNIT_ALIASES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(kilograms?|kgs?)\b", re.IGNORECASE), "kg"),
    (re.compile(r"\b(grams?|gms?|gr)\b", re.IGNORECASE), "g"),
    (re.compile(r"\b(milligrams?|mgs?)\b", re.IGNORECASE), "mg"),
    (re.compile(r"\b(litres?|liters?|ltrs?|ls?)\b", re.IGNORECASE), "l"),
    (re.compile(r"\b(millilitres?|milliliters?|mls?)\b", re.IGNORECASE), "ml"),
    (re.compile(r"\b(pieces?|pcs?|pc|nos?)\b", re.IGNORECASE), "pc"),
    (re.compile(r"\b(\d+)n\b", re.IGNORECASE), r"\1pc"),
    (re.compile(r"\b(packets?|pkts?|pkt|pouches?)\b", re.IGNORECASE), "pack"),
]

TYPO_FIXES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(poato|pottao|poatto)\b", re.IGNORECASE), "potato"),
    (re.compile(r"\bpwdr\b", re.IGNORECASE), "powder"),
    (re.compile(r"\bbttermilk\b", re.IGNORECASE), "buttermilk"),
    (re.compile(r"\bsunlower\b", re.IGNORECASE), "sunflower"),
    (re.compile(r"\bdriking\b", re.IGNORECASE), "drinking"),
    (re.compile(r"\bwhle\b", re.IGNORECASE), "whole"),
    (re.compile(r"\bliq\b", re.IGNORECASE), "liquid"),
    (re.compile(r"\bbasmatti\b", re.IGNORECASE), "basmati"),
    (re.compile(r"\btur\b", re.IGNORECASE), "toor"),
]

STOP_TOKENS: set[str] = {
    "and",
    "the",
    "of",
    "for",
    "with",
    "in",
    "pack",
    "combo",
    "mrp",
    "dairy",
}

_PUNCT_RE = re.compile(r"[^\w\s.-]")
_MULTI_SPACE_RE = re.compile(r"\s+")
_JOIN_QTY_RE = re.compile(r"(\d+(?:\.\d+)?)\s*(kg|g|mg|l|ml|pc)\b")


def normalize_text(text: str | None) -> str:
    """Normalize text for deterministic matching: lowercase, typo cleanup, unit aliases."""
    if not text:
        return ""
    norm = unicodedata.normalize("NFKC", str(text)).lower()
    norm = norm.replace("&", " and ")
    norm = _PUNCT_RE.sub(" ", norm)
    for pattern, fixed in TYPO_FIXES:
        norm = pattern.sub(fixed, norm)
    for pattern, canonical in UNIT_ALIASES:
        norm = pattern.sub(canonical, norm)
    norm = _JOIN_QTY_RE.sub(r"\1\2", norm)
    return _MULTI_SPACE_RE.sub(" ", norm).strip()


def tokenize(text: str | None) -> set[str]:
    """Return normalized tokens after removing stop words and noise fragments."""
    norm = normalize_text(text)
    return {
        tok
        for tok in norm.split()
        if tok not in STOP_TOKENS and (len(tok) > 1 or tok.isdigit())
    }