# Kirana Compare — Offline Product Matcher

Offline CLI for matching Daily Basket (`store_a.csv`) and ZoomCart (`store_b.csv`) product listings and generating `matches.csv`.

## Assumptions & Constraints

- **Offline execution:** The application performs all processing locally, with no external API calls or network dependencies at runtime.
- **Precision over recall:** Incorrect product matches are more costly than missed matches. Conflicting or ambiguous product attributes result in `NO_MATCH` or `REVIEW` rather than speculative matches.
- **Product identity:** Brand, product type, variant, quantity and pack count are considered when determining whether two listings represent the same product.
- **Price interpretation:** For ZoomCart prices formatted as `MRP ₹X | ₹Y`, the second value (`Y`) is treated as the selling price. This is an interpretation of the supplied dataset format.
- **Availability:** The `cheaper` field is left empty when the ZoomCart listing is unavailable, even if its displayed price is present.
- **Determinism:** Identical input files and application versions produce identical matching decisions and output.

# Deterministic Product Matcher CLI

Offline, deterministic product-matching and availability-aware price comparison CLI built with Python and `pandas`.

## Layout

```text
├── data/
│   ├── store_a.csv
│   └── store_b.csv
├── src/
│   ├── attributes.py
│   ├── cli.py
│   ├── csv_io.py
│   ├── matcher.py
│   ├── normalize.py
│   └── pricing.py
└── tests/
    ├── test_adversarial.py
    ├── test_attributes.py
    ├── test_cli.py
    ├── test_io.py
    ├── test_matcher.py
    └── test_normalize.py
```

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install pandas pytest
```

## Usage

```powershell
$env:PYTHONPATH="src"
python -m cli data\store_a.csv data\store_b.csv output
```

Optional thresholds:

```powershell
$env:PYTHONPATH="src"
python -m cli data\store_a.csv data\store_b.csv output --match-threshold 0.65 --review-threshold 0.45 --ambiguity-margin 0.08
```

Outputs written to `output/`:
* `matched.csv`
* `review.csv`
* `unmatched.csv`

## Architecture & Guarantees

* **100% offline & deterministic:** No external APIs, network calls, or hardcoded catalog lookups.
* **Defensive CSV ingestion (`src/csv_io.py`):** Validates required columns, unique IDs, UTF-8 BOM handling, and price parsing (including `MRP ... | <selling>` strings and missing prices for unavailable Store B items).
* **Normalization & attributes (`src/normalize.py`, `src/attributes.py`):** NFKC cleanup, unit aliases (`kg`/`g`/`l`/`ml`/`pc`), typo fixes, pack-count extraction, and variant tags.
* **Precision-first matching (`src/matcher.py`):** Hard gates for pack-count mismatches, polarity variant conflicts, and exclusive sub-category families before scoring; second-best margin checks route ambiguous ties to `REVIEW`.
* **Availability-aware pricing (`src/pricing.py`):** Emits `cheaper` (`A`, `B`, or `SAME`) only when status is `MATCH`, both prices are valid, and Store B is in stock.

## Tests

```powershell
$env:PYTHONPATH=".;src"
pytest -v
```