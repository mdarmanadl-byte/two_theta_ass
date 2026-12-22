from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import pandas as pd

from csv_io import InputValidationError, load_and_validate
from matcher import match_listing
from pricing import compute_cheaper


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="product-matcher",
        description="Deterministic offline product matching and price comparison CLI.",
    )
    parser.add_argument("store_a", type=Path, help="Path to Store A CSV file.")
    parser.add_argument("store_b", type=Path, help="Path to Store B CSV file.")
    parser.add_argument(
        "output_dir",
        type=Path,
        help="Directory where matched.csv, review.csv, and unmatched.csv will be written.",
    )
    parser.add_argument(
        "--match-threshold",
        type=float,
        default=0.65,
        help="Minimum score required for an automatic MATCH (default: 0.65).",
    )
    parser.add_argument(
        "--review-threshold",
        type=float,
        default=0.45,
        help="Minimum score required for REVIEW instead of NO_MATCH (default: 0.45).",
    )
    parser.add_argument(
        "--ambiguity-margin",
        type=float,
        default=0.08,
        help="Minimum score gap over the second-best candidate for MATCH (default: 0.08).",
    )
    return parser


def run_matching(
    store_a_df: pd.DataFrame,
    store_b_df: pd.DataFrame,
    match_threshold: float = 0.65,
    review_threshold: float = 0.45,
    ambiguity_margin: float = 0.08,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    b_rows: list[dict[str, Any]] = store_b_df.to_dict(orient="records")
    b_by_id: dict[str, dict[str, Any]] = {
        str(row.get("b_id", "")).strip(): row for row in b_rows
    }

    matched_rows: list[dict[str, Any]] = []
    review_rows: list[dict[str, Any]] = []
    unmatched_rows: list[dict[str, Any]] = []

    for row in store_a_df.to_dict(orient="records"):
        a_id = str(row.get("a_id", "")).strip()
        price_a = row.get("price")
        price_a_val = float(price_a) if price_a is not None and pd.notna(price_a) else None

        result = match_listing(
            row,
            b_rows,
            match_threshold=match_threshold,
            review_threshold=review_threshold,
            ambiguity_margin=ambiguity_margin,
        )

        b_match = b_by_id.get(result.b_id, {})
        price_b = b_match.get("price")
        price_b_val = float(price_b) if price_b is not None and pd.notna(price_b) else None
        avail_b = b_match.get("availability", "")

        cheaper = compute_cheaper(
            result.status,
            price_a_val,
            price_b_val,
            avail_b,
        )

        record = {
            "a_id": a_id,
            "b_id": result.b_id,
            "status": result.status,
            "score": round(result.score, 4),
            "qty_compatible": result.qty_compatible,
            "price_a": price_a_val,
            "price_b": price_b_val,
            "availability_b": avail_b,
            "cheaper": cheaper,
        }

        if result.status == "MATCH":
            matched_rows.append(record)
        elif result.status == "REVIEW":
            review_rows.append(record)
        else:
            unmatched_rows.append(record)

    columns = [
        "a_id",
        "b_id",
        "status",
        "score",
        "qty_compatible",
        "price_a",
        "price_b",
        "availability_b",
        "cheaper",
    ]

    return (
        pd.DataFrame(matched_rows, columns=columns),
        pd.DataFrame(review_rows, columns=columns),
        pd.DataFrame(unmatched_rows, columns=columns),
    )


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        store_a_df, store_b_df = load_and_validate(args.store_a, args.store_b)
    except InputValidationError as exc:
        print(f"Validation error: {exc}", file=sys.stderr)
        return 2

    matched_df, review_df, unmatched_df = run_matching(
        store_a_df,
        store_b_df,
        match_threshold=args.match_threshold,
        review_threshold=args.review_threshold,
        ambiguity_margin=args.ambiguity_margin,
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    matched_df.to_csv(args.output_dir / "matched.csv", index=False)
    review_df.to_csv(args.output_dir / "review.csv", index=False)
    unmatched_df.to_csv(args.output_dir / "unmatched.csv", index=False)

    print(
        f"Done: matched={len(matched_df)}, review={len(review_df)}, unmatched={len(unmatched_df)}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())