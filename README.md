# Kirana Compare — Offline Product Matcher

Offline CLI for matching Daily Basket (`store_a.csv`) and ZoomCart (`store_b.csv`) product listings and generating `matches.csv`.

## Assumptions & Constraints

- **Offline execution:** The application performs all processing locally, with no external API calls or network dependencies at runtime.
- **Precision over recall:** Incorrect product matches are more costly than missed matches. Conflicting or ambiguous product attributes result in `NO_MATCH` or `REVIEW` rather than speculative matches.
- **Product identity:** Brand, product type, variant, quantity and pack count are considered when determining whether two listings represent the same product.
- **Price interpretation:** For ZoomCart prices formatted as `MRP ₹X | ₹Y`, the second value (`Y`) is treated as the selling price. This is an interpretation of the supplied dataset format.
- **Availability:** The `cheaper` field is left empty when the ZoomCart listing is unavailable, even if its displayed price is present.
- **Determinism:** Identical input files and application versions produce identical matching decisions and output.