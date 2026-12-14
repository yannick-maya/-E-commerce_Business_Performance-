# Excel Layer

Deliverable: **`excel/E-commerce_Business_Performance.xlsx`** — a 14-sheet analysis workbook built from the
star schema in `data/processed/`. Excel is used here as the *presentation and pivot* surface and as a
second reconciliation of the SQL results, not as the tool of record: every figure is produced first in
`sql/postgres/` and independently in `scripts/03_business_answers.py`.

## How it is built

| Step | Script | What it does |
|---|---|---|
| 1 | `scripts/05_build_excel.py` | writes all 13 analysis sheets with `xlsxwriter`, embeds 10 native charts |
| 2 | `scripts/06_add_pivots.py` | opens the file through Excel COM and adds 3 real pivot tables on `Orders_Clean` |

```powershell
python scripts/05_build_excel.py
python scripts/06_add_pivots.py      # Windows + Excel required
```

`xlsxwriter` cannot create pivot tables, which is why the build is a two-pass job. `06_add_pivots.py` is
idempotent: it clears any previously built pivot before rebuilding.

## Workbook layout

| Sheet | Content |
|---|---|
| `Cover` | identity, scope, seven headline KPIs, navigation |
| `Dashboard` | 8 KPI cards, 4 native charts, the "read this first" verdict |
| `KPI_Summary` | the ten required answers, what they mean in practice, Python vs SQL reconciliation |
| `Monthly` | 37 months of gross / refund / net revenue, AOV, conversion, month-over-month |
| `Products` | product scorecard at line-item grain, revenue share, refund rate |
| `Channels` | four traffic sources and five campaigns, revenue per session |
| `Devices` | desktop vs mobile, conversion gap by year, device × source matrix |
| `Funnel` | seven stages, step conversion, where the leak is |
| `Landing_Pages` | conversion by landing page overall and per year |
| `Refunds` | concentration by product, the Aug–Sep 2014 Mr. Fuzzy incident, refund lag |
| `Customers` | new vs returning, returning share by year |
| `Orders_Clean` | 32,313-row clean order fact — the source range for the pivot tables |
| `Data_Quality` | profiling, integrity checks, cleaning rules C1–C12, limitations |
| `Pivot_Analysis` | 3 native pivot tables: year × device, product, channel |

## Reconciliation (the workbook's own audit)

| Metric | Workbook | SQL | Match |
|---|---:|---:|---|
| Total orders | 32,313 | 32,313 | yes |
| Gross revenue | $1,938,509.75 | $1,938,509.75 | yes |
| Refund value | $85,338.69 | $85,338.69 | yes |
| Net revenue | $1,853,171.06 | $1,853,171.06 | yes |
| Sessions | 472,871 | 472,871 | yes |
| Units sold | 40,025 | 40,025 | yes |

The three pivots on `Pivot_Analysis` sum to the same gross revenue and order count, which is what makes
them a check rather than a decoration.

## Things worth knowing before you edit it

- **`Orders_Clean` is a plain range, deliberately.** A pivot cache created from a range that sits inside
  an Excel table swallows the header row as a data record; the pivots silently gain a phantom row and
  lose one order. If you convert the range to a table, refresh the pivots and re-check the totals.
- **Pivot captions follow your Excel UI language.** The build forces `Values → Measure` and the grand
  total to English where the object model allows it; the row-field subtotal labels still come from Excel.
- **Revenue grain differs by design.** `Products` is line-item grain (a product's own sales);
  `Pivot_Analysis` is order grain (the whole basket, attributed to the primary product). Both reconcile
  to the same total — use line-item grain to judge a product, order grain to judge the basket.
- **Percentages are stored as fractions** with percentage number formats, so charts and pivots can do
  arithmetic on them.
- **Two partial months** (2012-03, 2015-03) are kept in the monthly bridge and excluded from rankings.

## Power Query equivalent (if you want to refresh from source)

The workbook ships with the aggregates already materialised. To rebuild it from `data/raw/` inside Excel:

1. `Data → Get Data → From Text/CSV` on each of the seven extracts, locale English (US).
2. Promote headers; type IDs as Whole Number, `*_usd` as Decimal Number, `created_at` as Date/Time.
3. Trim and lowercase `utm_source`, `utm_campaign`, `device_type`.
4. Replace the literal text `"NULL"` in the UTM and referer columns with a real null (rule C9).
5. Add `traffic_source = if [utm_source] = null then "direct" else [utm_source]`, and
   `visitor_type` from `is_repeat_session`.
6. Merge `order_items` and `order_item_refunds` **after** aggregating refunds to item grain, so revenue
   never fans out (rule C8).
7. Load to table on `Orders_Clean`, then refresh the pivots.

## Conventions

- No manual edits in `Orders_Clean` — the sheet is a rebuild artefact; change the pipeline instead.
- Currency `$#,##0.00`, percentages `0.00%`, dates `yyyy-mm-dd`.
- Every sheet is set to A4 landscape, one page wide, for printing.
