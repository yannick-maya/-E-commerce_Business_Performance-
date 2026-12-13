# 03 — Data Preparation & Transformation Log

Every transformation applied to the raw extracts must be recorded here: what changed, why, and how it
can be reproduced. This is the audit trail that makes the cleaned datasets a deliverable in their own
right.

**Environment:** Excel (Power Query) + MySQL 8 load scripts. Python scripts in `scripts/` mirror the
same logic for reproducibility and are the reference implementation.

## 1. Import

| Step | Action | Rationale |
|---|---|---|
| 1.1 | Import each CSV as a separate query; do not merge at import | preserves raw grain, makes row counts verifiable |
| 1.2 | Set locale to English (US) for decimal separators | avoids `1,234` / `1.234` ambiguity in currency |
| 1.3 | Promote headers, remove total/summary rows if present | extracts sometimes carry a footer row |

## 2. Profiling (record actual values on import)

| Table | Rows | Columns | Min date | Max date | Duplicate PK | Nulls (field: count) |
|---|---|---|---|---|---|---|
| `website_sessions` | — | — | — | — | — | — |
| `website_pageviews` | — | — | — | — | — | — |
| `orders` | — | — | — | — | — | — |
| `order_items` | — | — | — | — | — | — |
| `order_item_refunds` | — | — | — | — | — | — |
| `products` | — | — | — | — | — | — |

`scripts/01_profile_data.py` writes this table automatically to
`reports/exports/profiling_report.csv`.

## 3. Cleaning rules

| ID | Table | Rule | Decision | Justification |
|---|---|---|---|---|
| C1 | all | Rename columns to `snake_case` | applied | consistent naming across tools |
| C2 | all | Cast `*_id` to integer, `*_usd` to decimal(10,2), `created_at` to datetime | applied | comparison and aggregation correctness |
| C3 | all | Remove exact duplicate rows | applied | protects the grain |
| C4 | `website_sessions` | Keep `utm_source` NULL, add `traffic_source = COALESCE(utm_source,'direct')` | applied | NULL = direct traffic, it is information, not an error |
| C5 | `website_sessions` | Trim/lower `utm_source`, `device_type` | applied | prevents `Desktop` / `desktop` split |
| C6 | `website_pageviews` | Keep all rows; no dedupe (a page can legitimately be viewed twice) | applied | dedupe would destroy funnel counts |
| C7 | `orders` | Drop rows with `price_usd <= 0` or `items_purchased < 1` (log the count) | applied | economically impossible, would distort AOV |
| C8 | `order_item_refunds` | Keep refunds whose date is after the order date; flag the rest | applied | preserves refund value while surfacing inconsistency |
| C9 | `products` | No category in source → derive `price_band` from selling price | documented | satisfies "categories or types, where available" |
| C10 | all | Do not impute missing `user_id` or session links; flag instead | applied | imputation would invent behaviour |

**Rule of engagement:** no row is deleted without a count and a reason recorded in this file.

## 4. Derived fields

| Field | Definition | Used in |
|---|---|---|
| `traffic_source` | `COALESCE(utm_source, 'direct')` | channel analysis, dashboard slicer |
| `visitor_type` | `New` if `is_repeat_session = 0` else `Returning` | behaviour comparison |
| `converted` | 1 if the session has ≥ 1 order | conversion rate |
| `year_month` | `DATE_FORMAT(created_at,'%Y-%m')` | trend charts |
| `price_band` | `<50` Entry, `50–99` Core, `100+` Premium | product type analysis |
| `net_revenue_usd` | `gross_revenue_usd − refund_usd` | profitability view |
| `gross_profit_usd` | `price_usd − cogs_usd` | margin analysis |
| `refund_rate_pct` | `refund_usd / revenue_usd` | refund concentration |

## 5. Aggregation grain rules

| Dataset | Grain | Warning |
|---|---|---|
| `fact_orders` | one row per order | never join `order_items` before summing revenue |
| `fact_order_items` | one row per line item | revenue here ≠ `orders.price_usd` when an order has 2+ items |
| `fact_sessions` | one row per session | denominator for conversion; must not be filtered by order fields |
| `vw_monthly_kpis` | one row per month | pre-aggregated, safe for trend visuals |

## 6. Known data limitations (to disclose in the report)

1. No marketing spend → no CAC/ROAS; channel value is expressed per session, not per dollar spent.
2. No product category field → product types are derived, therefore indicative.
3. Limited date range → seasonal statements are directional only.
4. Refunds can post in a later month than the order → monthly net revenue is allocation-dependent.
5. Business is small-scale (few products) → rankings are sensitive to a single product decision.

## 7. Reproduction

```powershell
python -m pip install pandas numpy
python scripts/01_profile_data.py     # profiling report
python scripts/02_build_model.py      # data/processed/*.csv
```

Or, in Excel: **Data → Get Data → From Folder** on `data/raw/`, then apply rules C1–C9 in Power Query and
export as CSV to `data/processed/`.
