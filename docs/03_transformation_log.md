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

## 2. Profiling (actual values, run on 2026-12-14)

| Table | Rows | Columns | Min date | Max date | Duplicate PK | Nulls |
|---|---:|---:|---|---|---:|---|
| `website_sessions` | 472,871 | 9 | 2012-03-19 08:04 | 2015-03-19 07:59 | 0 | 289,901 (utm_source, utm_campaign, utm_content, http_referer — direct traffic) |
| `website_pageviews` | 1,048,575 | 4 | 2012-03-19 08:04 | 2015-01-16 19:03 | 0 | 0 |
| `orders` | 32,313 | 8 | 2012-03-19 10:42 | 2015-03-19 05:38 | 0 | 0 |
| `order_items` | 40,025 | 7 | 2012-03-19 10:42 | 2015-03-19 05:38 | 0 | 0 |
| `order_item_refunds` | 1,731 | 5 | 2012-04-06 11:32 | 2015-04-01 18:11 | 0 | 0 |
| `products` | 4 | 3 | 2012-03-19 08:00 | 2014-02-05 10:00 | 0 | 0 |

**Result of the integrity checks:** zero orphan foreign keys, zero duplicate primary keys, zero
impossible values (`price_usd > 0`, `items_purchased >= 1`, `cogs <= price`), zero unparseable dates.
**No rows were removed by cleaning** — the dataset is internally consistent.

Three observations that matter for the analysis:

1. **Pageview tracking covers 89.2% of sessions** (421,956 / 472,871). Funnel analysis must use the
   tracked-session denominator.
2. **Refunds extend to 2015-04-01**, after the last order (2015-03-19), which is the expected refund lag
   (mean 9.1 days, min 2, max 16). Monthly net revenue is therefore slightly allocation-dependent.
3. **`utm_source` is null for 83,328 sessions (17.6%)** — this is direct traffic, not a defect. It is
   labelled `direct` and preserved.

`scripts/01_profile_data.py` regenerates `reports/exports/profiling_report.csv` and
`reports/exports/quality_checks.csv`.

## 3. Cleaning rules

The same twelve rules are implemented twice and must stay in sync: in `scripts/02_build_model.py`
(Python reference implementation), in `sql/01b_normalise.sql` / `sql/postgres/` (warehouse load),
and listed verbatim on the `Data_Quality` sheet of the Excel workbook.

| ID | Scope | Rule | Decision | Justification |
|---|---|---|---|---|
| C1 | all | Rename every column to `snake_case`; cast IDs to integer, money to `decimal(10,2)`, timestamps to `datetime` (`errors='coerce'`) | applied | comparison and aggregation correctness; 0 unparseable dates |
| C2 | all | Preserve the source grain: one row per session / pageview / order / order item / refund | applied | verified unique on every primary key, so no dedupe was needed |
| C3 | all | Remove no rows and impute nothing | applied | every check passes; the data is delivered as-is with flags rather than edits |
| C4 | `website_sessions` | `traffic_source = COALESCE(utm_source,'direct')`, trimmed and lowercased | applied | NULL means direct traffic, which is information, not a defect |
| C5 | `website_sessions` | Derive `device_type` (trimmed, lowercased) and `visitor_type` (`New` / `Returning` from `is_repeat_session`) | applied | prevents `Desktop` / `desktop` splits and exposes the repeat base |
| C6 | `orders` | Derive `order_date`, `year`, `quarter`, `month`, `year_month` from `created_at` | applied | every tool slices the same calendar |
| C7 | `order_items` | Derive `price_band` from list price (Entry < $50, Core $50-99, Premium $100+) | documented | the source has no category field; this is the disclosed proxy |
| C8 | refunds | Aggregate refund value to order and order-item grain *before* joining | applied | stops a multi-item order from fanning out revenue |
| C9 | `website_sessions` | Normalise the literal text `'NULL'` in `utm_source`, `utm_campaign`, `utm_content` and `http_referer` to a real NULL | applied | the extract encodes missing UTM tags as the string `'NULL'`; without this, direct traffic appears as a fourth paid channel (83,328 sessions) |
| C10 | aggregates | Flag the two partial months (2012-03, 2015-03) and exclude them from rankings and seasonality | applied | a half month understates totals and distorts month-over-month |
| C11 | `website_pageviews` | Keep all rows; document that pageview tracking covers 421,956 of 472,871 sessions (89.2%) | documented | funnel percentages must use the tracked-session denominator |
| C12 | all | Reconcile the model against SQL with automated checks | applied | 36 of 36 checks match the Python control layer (see `reports/exports/sql_validation.md`) |

**Rule of engagement:** no row is deleted without a count and a reason recorded in this file. In this
dataset the count was zero - which is itself a finding, and it is reported as one.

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
