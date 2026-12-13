# Power BI Layer

## 1. Data model (star schema)

Import the reporting views from `sql/04_reporting_views.sql` — do **not** import raw tables.

```
                 dim_calendar
                      │ date_key
                      │
   dim_product ──── fact_orders ──── dim_channel
        │                │
        │                │
        └─── fact_order_items ──── dim_device
                      │
                 fact_sessions
```

| Table | Grain | Source view | Rows |
|---|---|---|---|
| `fact_orders` | one order | `vw_orders` | ~ order count |
| `fact_order_items` | one line item | `vw_order_items` | ~ 1.2 × orders |
| `fact_sessions` | one session | `vw_sessions` | ~ 3–4 × orders |
| `dim_calendar` | one day | `dim_calendar` | full date range |
| `dim_product` | one product | `products` | 8 (grows over time) |

### Relationship rules

- `dim_calendar[date_key]` 1 → * `fact_orders[order_date]` (single direction)
- `dim_calendar[date_key]` 1 → * `fact_sessions[session_date]`
- `dim_product[product_id]` 1 → * `fact_order_items[product_id]`
- `fact_orders` and `fact_sessions` link on `website_session_id` but **must remain separate**:
  filtering sessions by order attributes (or vice-versa) creates a many-to-many trap and silent
  revenue under-counting. Use slicers from dimensions only.
- Mark `dim_calendar` as the date table.

## 2. Page plan

| Page | Content | Primary question answered |
|---|---|---|
| **1. Executive Summary** | 6 KPI cards, revenue trend, net revenue vs refunds, top 5 products | Are we growing and how healthy is the growth? |
| **2. Sales & Products** | Revenue by month (matrix), product ranking, price band, basket size | What sells, and what is worth pushing? |
| **3. Traffic & Conversion** | Sessions by channel and device, funnel, CONVERTED rate matrix | Where does traffic fail to become revenue? |
| **4. Refunds** | Refund value trend, refund rate by product, refund lag | Where is value leaking? |
| **5. Detail** | Drill-through table: order and session level | Audit a specific number |

### Slicers (page-level)

`Year-Month` range · `Traffic source` · `Device type` · `Product` · `Visitor type (New/Returning)`

### Design conventions

- One accent colour for revenue, one for refunds (red), neutral grey for context.
- Never show a percentage without its denominator in the tooltip.
- Every visual has a title stating the insight, not the field name (e.g. "Non-brand search converts
  2× better than social, on 3× fewer sessions").
- Use `Convert to` measures with explicit formats; no implicit aggregation of raw columns.

## 3. DAX measure library

Create a dedicated measures table (`_Measures`) and keep every measure there.

```dax
-- Core volumes
Total Orders        = DISTINCTCOUNT ( fact_orders[order_id] )
Total Sessions      = COUNTROWS ( fact_sessions )
Total Users         = DISTINCTCOUNT ( fact_sessions[user_id] )

-- Revenue
Total Revenue       = SUM ( fact_orders[gross_revenue_usd] )
Total COGS          = SUM ( fact_orders[cogs_usd] )
Gross Profit        = [Total Revenue] - [Total COGS]
Gross Margin %      = DIVIDE ( [Gross Profit], [Total Revenue] )

-- Refunds
Total Refunds       = SUM ( fact_orders[refund_usd] )
Net Revenue         = [Total Revenue] - [Total Refunds]
Refund Rate %       = DIVIDE ( [Total Refunds], [Total Revenue] )
Orders With Refund  = CALCULATE ( [Total Orders], fact_orders[refund_events] > 0 )

-- Averages
Avg Order Value     = DIVIDE ( [Total Revenue], [Total Orders] )
Revenue per Session = DIVIDE ( [Total Revenue], [Total Sessions] )
Pageviews per Session = DIVIDE ( SUM ( fact_sessions[pageviews] ), [Total Sessions] )

-- Conversion
Converting Sessions = CALCULATE ( [Total Sessions], fact_sessions[converted] = 1 )
Conversion Rate %   = DIVIDE ( [Converting Sessions], [Total Sessions] )
New Visitor CVR %   = DIVIDE (
                          CALCULATE ( [Converting Sessions], fact_sessions[visitor_type] = "New" ),
                          CALCULATE ( [Total Sessions],      fact_sessions[visitor_type] = "New" )
                      )
Returning CVR %     = DIVIDE (
                          CALCULATE ( [Converting Sessions], fact_sessions[visitor_type] = "Returning" ),
                          CALCULATE ( [Total Sessions],      fact_sessions[visitor_type] = "Returning" )
                      )

-- Time intelligence (requires dim_calendar marked as date table)
Revenue MoM %       = VAR prev = CALCULATE ( [Total Revenue], DATEADD ( dim_calendar[date_key], -1, MONTH ) )
                      RETURN DIVIDE ( [Total Revenue] - prev, prev )
Revenue YTD         = TOTALYTD ( [Total Revenue], dim_calendar[date_key] )
Revenue 3M Avg      = AVERAGEX (
                          DATESINPERIOD ( dim_calendar[date_key], MAX ( dim_calendar[date_key] ), -3, MONTH ),
                          [Total Revenue]
                      )

-- Ranking
Product Revenue Rank = RANKX ( ALLSELECTED ( dim_product[product_name] ), [Total Revenue] )
Top 5 Product Revenue =
    CALCULATE ( [Total Revenue], KEEPFILTERS ( TOPN ( 5, ALLSELECTED ( dim_product[product_name] ), [Total Revenue] ) ) )

-- Diagnostics
Revenue Share %     = DIVIDE ( [Total Revenue], CALCULATE ( [Total Revenue], ALLSELECTED () ) )
Sessions Share %    = DIVIDE ( [Total Sessions], CALCULATE ( [Total Sessions], ALLSELECTED () ) )
Revenue per Session Gap % = DIVIDE ( [Revenue per Session],
                                     CALCULATE ( [Revenue per Session], ALL ( dim_channel ) ) ) - 1
```

## 4. Build checklist

- [ ] Import the reporting views.
- [ ] Set data types (currency, %, whole number) and mark `dim_calendar` as date table.
- [ ] Create `_Measures` table and paste the DAX library.
- [ ] Build the five pages, apply the page-level slicers.
- [ ] Add a tooltip page with denominator + segment context.
- [ ] Validate every KPI card against the SQL outputs before publishing.
- [ ] Save as `powerbi/E-commerce_Business_Performance.pbix`.

## 5. KPI validation (do this before the report is written)

Run `sql/04_reporting_views.sql`, then:

```sql
SELECT * FROM vw_kpi_summary;
```

Each of the six KPI cards must match this result exactly. Any mismatch is a model problem, not a
formatting problem.
