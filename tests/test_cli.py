from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from cli import main


def test_cli_end_to_end_outputs(tmp_path: Path):
    store_a = tmp_path / "store_a.csv"
    store_b = tmp_path / "store_b.csv"
    out_dir = tmp_path / "out"

    store_a.write_text(
        "a_id,brand,name,size,price\n"
        "A1,Brew House,Instant Coffee,50 g,145.00\n"
        "A2,Krishna Valley,Toned Milk,1 L,50.00\n"
        "A3,Deccan Gold,Toor Dal,1 kg,120.00\n",
        encoding="utf-8",
    )
    store_b.write_text(
        "b_id,title,price,availability\n"
        "B1,Brew House Instant Coffee 50g,MRP ₹160 | ₹151,In stock\n"
        "B2,Krishna Valley Toned Milk | 1 Ltr,,Currently unavailable\n"
        "B3,Deccan Gold Toor Dal 1 KG x 2,210.00,In stock\n",
        encoding="utf-8",
    )

    rc = main([str(store_a), str(store_b), str(out_dir)])
    assert rc == 0

    matched = pd.read_csv(out_dir / "matched.csv")
    unmatched = pd.read_csv(out_dir / "unmatched.csv")
    review = pd.read_csv(out_dir / "review.csv")

    assert set(matched["a_id"]) == {"A1", "A2"}
    assert matched.loc[matched["a_id"] == "A1", "cheaper"].iloc[0] == "A"
    assert pd.isna(matched.loc[matched["a_id"] == "A2", "cheaper"].iloc[0])
    assert set(unmatched["a_id"]) == {"A3"}
    assert len(review) == 0


def test_cli_validation_error_exit_code(tmp_path: Path):
    store_a = tmp_path / "store_a.csv"
    store_b = tmp_path / "store_b.csv"
    out_dir = tmp_path / "out"

    store_a.write_text("a_id,brand\nA1,Bad\n", encoding="utf-8")
    store_b.write_text("b_id,title,price,availability\nB1,Item,10,In stock\n", encoding="utf-8")

    rc = main([str(store_a), str(store_b), str(out_dir)])
    assert rc == 2