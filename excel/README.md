# Excel Layer

Excel is used for the **cleaning and preparation** stage (Task 1.6) and as a secondary validation
surface — not as the analysis tool of record.

## Workbook layout

`excel/E-commerce_Preparation.xlsx`

| Sheet | Purpose |
|---|---|
| `README` | scope, source files, refresh date |
| `sessions_raw` | `website_sessions.csv` imported unchanged |
| `pageviews_raw` | `website_pageviews.csv` imported unchanged |
| `orders_raw` | `orders_mav.csv` imported unchanged |
| `order_items_raw` | `order_items.csv` imported unchanged |
| `refunds_raw` | `order_item_refunds.csv` imported unchanged |
| `products_raw` | `products.csv` imported unchanged |
| `qc_checks` | row counts, duplicate PKs, orphan FKs, date ranges, null counts |
| `cleaned_orders` | Power Query output of `orders_raw` |
| `cleaned_sessions` | Power Query output with `traffic_source`, `visitor_type` |
| `kpi_check` | pivot-based totals to reconcile against SQL |

## Power Query steps (applied per table)

1. `Data → From Text/CSV` on `data/raw/…`, locale English (US).
2. Promote headers; change types: IDs `Whole Number`, `*_usd` `Decimal Number`, `created_at`
   `Date/Time`.
3. `Remove Duplicates` on the primary key only.
4. `Trim` + `Lowercase` on `utm_source`, `utm_campaign`, `device_type`.
5. `Add Column → Conditional Column`: `traffic_source = if [utm_source] = null then "direct" else [utm_source]`.
6. `Add Column → Conditional Column`: `visitor_type = if [is_repeat_session] = 1 then "Returning" else "New"`.
7. `Filter Rows`: `price_usd > 0`, `items_purchased >= 1` (log removed row count in `qc_checks`).
8. `Close & Load To → Table` on the `cleaned_*` sheet (do not load the raw queries to the model).

## Reconciliation before export

| Metric | Excel pivot | SQL | Match |
|---|---|---|---|
| Total orders | | | |
| Total revenue | | | |
| Total refunds | | | |
| Total sessions | | | |

Any mismatch must be explained (type coercion, duplicate removal, filtered rows) **before** the
cleaned files are used in Power BI.

## Conventions

- No manual editing of cells in `*_raw` sheets — all logic lives in Power Query so the workbook can be
  refreshed in one click.
- Freeze the header row, format currency as `$#,##0.00`.
- Keep conditional formatting only on `qc_checks` (red = failed check).
