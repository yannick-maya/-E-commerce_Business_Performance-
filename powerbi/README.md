# Power BI Layer

Deliverable: **`powerbi/E-commerce_Business_Performance.pbix`** — built in Power BI Desktop. A `.pbix`
cannot be generated headlessly, so this file is the build specification; it has been corrected against the
**validated PostgreSQL 18 views** (`sql/postgres/04_reporting_views.sql`) and the reconciled exports in
`reports/exports/`.

## 0. Prerequisites (5 minutes)

1. Install Power BI Desktop.
2. Build the local warehouse if it is not already there:
   ```powershell
   python scripts\04_load_postgres.py
   ```
   PostgreSQL runs on `localhost:5434` (or `5432` depending on your install), database
   `maven_fuzzy_factory`, user `postgres`, password `0000`.
3. Control query — this must return the seven numbers in section 5 before you open Power BI:
   ```sql
   SELECT * FROM vw_kpi_summary;
   ```
4. If PostgreSQL is not reachable, load the equivalent CSVs from `data/processed/` instead
   (`fact_orders.csv`, `fact_sessions.csv`, `fact_order_items.csv`, `dim_calendar.csv`,
   `dim_product.csv`). The column names and values are identical to the views.

## 1. Data model (star schema)

```
                         dim_calendar (1,097 days)
                          /                  \
                         /                    \
   dim_product ── fact_orders          fact_sessions ── dim_channel / dim_device
                       \                    /
                        \                  /
                   fact_order_items (line item)
```

| Table | Grain | Source | Rows |
|---|---|---:|---:|
| `fact_orders` | one order | `vw_orders` | 32,313 |
| `fact_order_items` | one line item | `vw_order_items` | 40,025 |
| `fact_sessions` | one session | `vw_sessions` | 472,871 |
| `dim_calendar` | one day | view `dim_calendar` | 1,097 (2012-03-19 → 2015-03-19) |
| `dim_product` | one product | `products` (or distinct `product_id/name` from `vw_order_items`) | 4 |
| `dim_channel` | one traffic source | distinct `traffic_source` from `vw_sessions` | 4 |
| `dim_device` | one device | distinct `device_type` from `vw_sessions` | 2 |
| `_Measures` | no rows | entered data (holds every DAX measure) | 0 |

`dim_channel` and `dim_device` are **derived in Power Query** — they are not SQL views. In Power BI:
duplicate `vw_sessions` → keep only `traffic_source` (or `device_type`) → **Remove Duplicates** → rename
the query. Do the same for `dim_product` if you do not import the `products` table.

### Relationships (all single direction, dimension → fact)

| From (1) | To (*) | Purpose |
|---|---|---|
| `dim_calendar[date_key]` | `fact_orders[order_date]` | revenue over time |
| `dim_calendar[date_key]` | `fact_sessions[session_date]` | sessions over time |
| `dim_product[product_id]` | `fact_order_items[product_id]` | product revenue at line-item grain |
| `dim_product[product_id]` | `fact_orders[primary_product_id]` | basket attribution at order grain |
| `dim_channel[traffic_source]` | `fact_orders[traffic_source]`, `fact_sessions[traffic_source]` | one slicer drives both facts |
| `dim_device[device_type]` | `fact_orders[device_type]`, `fact_sessions[device_type]` | one slicer drives both facts |

**Do not create a relationship between `fact_orders` and `fact_sessions`.** They share
`website_session_id`, but linking them creates a many-to-many path and silently under-counts revenue.
Use dimensions as slicers only. Right-click `dim_calendar` → **Mark as date table** using `date_key`.

### The grain trap (read before building product visuals)

Revenue exists at two grains:

- `fact_orders[gross_revenue_usd]` = whole basket attributed to the primary product.
  Mr. Fuzzy shows **$1,419,767.83** here.
- `fact_order_items[revenue_usd]` = the product's own line items. Mr. Fuzzy shows **$1,211,057.74**
  here, which is what the Python scorecard and the report use.

Both sum to $1,938,509.75. Use the `Product Revenue` / `Product Refund Rate %` measures (line-item grain)
on every product visual; use `[Total Revenue]` only for overall KPIs and basket analysis. This is the same
distinction documented on the Excel `Pivot_Analysis` sheet.

## 2. Page plan

| Page | Visuals | Question answered |
|---|---|---|
| **1. Executive Summary** | 6 KPI cards, net revenue trend, net vs refunds, top 5 products (line-item) | Are we growing, and how healthy is the growth? |
| **2. Sales & Products** | month × revenue matrix, product ranking, price-band bars, basket-size bars | What sells, and what is worth pushing? |
| **3. Traffic & Conversion** | sessions by channel, sessions by device, funnel, CVR by channel/device | Where does traffic fail to become revenue? |
| **4. Refunds** | refund value trend, refund rate by product, refund-lag histogram | Where is value leaking? |
| **5. Detail** | drill-through table: order id, date, source, device, product, revenue, refund | Audit a specific number |

Small helper tables: import `reports/exports/funnel.csv`, `landing_pages.csv`, `cross_sell.csv` and
`refund_lag.csv` as **disconnected** tables (no relationships) for the funnel, landing-page, bundle and
refund-lag visuals. They are pre-aggregated from the same validated model.

### Slicers (put on every analysis page, sync across pages)

`dim_calendar[year_month]` · `dim_channel[traffic_source]` · `dim_device[device_type]` ·
`dim_product[product_name]` · `fact_sessions[visitor_type]`

Note: `visitor_type` lives on `fact_sessions`; if you want it to slice revenue too, derive a
`dim_visitor_type` table with the two values (`New`, `Returning`) and relate it to both facts.

### Design conventions

- One accent colour for revenue, red for refunds, neutral grey for context.
- Every visual title states the insight, not the field name (e.g. "Mobile is 31% of sessions but 14% of
  revenue — AOV is identical").
- Never show a percentage without its denominator in the tooltip.
- Use explicit measures with formats; switch **implicit aggregations** off for all numeric columns.

## 3. DAX measure library

Paste the full library from **`powerbi/measures.dax`** into the `_Measures` table. It contains the
core volumes, revenue, refunds, averages, conversion, time intelligence, ranking, grain-aware product
measures and diagnostics. The critical ones to validate first:

```dax
Total Orders    = DISTINCTCOUNT ( fact_orders[order_id] )
Total Sessions  = COUNTROWS ( fact_sessions )
Total Revenue   = SUM ( fact_orders[gross_revenue_usd] )
Total Refunds   = SUM ( fact_orders[refund_usd] )
Net Revenue     = [Total Revenue] - [Total Refunds]
Avg Order Value = DIVIDE ( [Total Revenue], [Total Orders] )
Conversion Rate % = DIVIDE ( [Converting Sessions], [Total Sessions] )
Product Revenue = SUM ( fact_order_items[revenue_usd] )
Product Refund Rate % = DIVIDE ( SUM ( fact_order_items[refund_usd] ), [Product Revenue] )
```

## 4. Build checklist

- [ ] 1. Open Power BI Desktop → **Get Data → PostgreSQL database** → `localhost`, database
      `maven_fuzzy_factory`; select `dim_calendar`, `vw_orders`, `vw_sessions`, `vw_order_items`, `products`.
      (Or **Get Data → Text/CSV** on the five files in section 0.)
- [ ] 2. In Power Query, derive `dim_channel`, `dim_device` (and `dim_product` if needed), then
      **Close & Apply**. Set types: currency = Decimal Number, counts = Whole Number, dates = Date.
- [ ] 3. Build the seven relationships above. Delete any auto-detected relationship between the two
      fact tables. Mark `dim_calendar` as date table.
- [ ] 4. Create `_Measures` (**Enter Data**, one blank column) and paste `powerbi/measures.dax`.
- [ ] 5. Format measures: currency `$#,##0.00`, percentages `0.00%`, counts `#,##0`.
- [ ] 6. Build page 1 (cards + trend), then pages 2–5. Add the disconnected helper CSVs where needed.
- [ ] 7. Add slicers; enable **Sync slicers** across pages 1–4. Turn drill-through on for page 5 using
      `fact_orders[order_id]`.
- [ ] 8. Add a tooltip page showing the denominator (e.g. sessions for a CVR, revenue for a refund rate).
- [ ] 9. Validate every card against section 5 **before** styling. Any mismatch is a model problem.
- [ ] 10. Save as `powerbi/E-commerce_Business_Performance.pbix`.

## 5. KPI validation (non-negotiable)

| KPI | Expected value |
|---|---:|
| Total orders | 32,313 |
| Gross revenue | $1,938,509.75 |
| Total refunds | $85,338.69 |
| Net revenue | $1,853,171.06 |
| Average order value | $59.99 |
| Total sessions | 472,871 |
| Conversion rate | 6.83% |
| Product revenue — Mr. Fuzzy (line item) | $1,211,057.74 |
| Refund rate — Birthday Sugar Panda | 6.04% |

The first seven come from `vw_kpi_summary`; the last two from the product scorecard
(`reports/exports/scorecard_product.csv`) and the SQL diagnostic results
(`reports/exports/sql_results/03_advanced_analysis.txt`).

## 6. If a number is wrong

1. Check for an accidental `fact_orders` ↔ `fact_sessions` relationship → delete it.
2. Check that the product visual uses `Product Revenue`, not `[Total Revenue]`.
3. Check that `converted` is read from `fact_sessions` (472,871 sessions → 32,313 converted), not from
   the pre-aggregated `orders` column of a sliced table.
4. Re-run `python scripts\04_load_postgres.py` and `SELECT * FROM vw_kpi_summary;` — the warehouse is the
   reference, not the visual.
