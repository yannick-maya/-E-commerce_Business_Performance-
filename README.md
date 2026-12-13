# E-commerce Business Performance & Customer Behaviour Analysis

**Client:** Maven Fuzzy Factory (fictional e-commerce company)
**Programme:** AnalystLab Africa — Experience Lab Internship, Week 2
**Tracks:** Data Analytics (Excel · SQL · Power BI) + Data Science (Python EDA)
**Status:** In progress — data ingestion pending

---

## 1. Business context

Maven Fuzzy Factory sells products online and monetises traffic acquired through paid and organic
marketing channels. Management has three questions it cannot answer reliably today:

1. **Are we growing?** Revenue by month, order volume, average order value.
2. **Where does the money come from?** Which products, campaigns, channels and devices actually drive
   revenue rather than just traffic.
3. **Where do we leak value?** Low-converting traffic segments and refunded revenue.

Traffic, pageview, order, product and refund history has been provided. Raw traffic is **not** a
business result: the objective of this project is to convert six operational tables into a single,
decision-ready view of commercial performance.

## 2. Project objective

Use data to identify business performance gaps, understand customer behaviour, and recommend
concrete actions to improve e-commerce performance.

### Decision questions the analysis must answer

| # | Business question | Owner |
|---|-------------------|-------|
| 1 | How much revenue and how many orders did we generate? | Finance / Management |
| 2 | Which products and product types drive revenue? | Merchandising |
| 3 | Which marketing channels and devices bring traffic — and which bring *orders*? | Marketing |
| 4 | What share of sessions converts, and where does the funnel drop? | Product / Growth |
| 5 | How much value is lost to refunds, and on which products? | Operations |
| 6 | Is growth driven by volume, price, or mix? | Management |

## 3. Datasets

Raw files are expected in `data/raw/` (not committed — see `data/README.md`).

| File | Grain | Key |
|------|-------|-----|
| `website_sessions.csv` | one row per website session | `website_session_id` |
| `website_pageviews.csv` | one row per pageview | `website_pageview_id` |
| `orders_mav.csv` | one row per order | `order_id` |
| `order_items.csv` | one row per line item | `order_item_id` |
| `order_item_refunds.csv` | one row per refunded line item | `order_item_refund_id` |
| `products.csv` | one row per product | `product_id` |
| `maven_fuzzy_factory_data_dictionary.csv` | field definitions | — |

## 4. Repository structure

```
E-commerce_Business_Performance/
├── data/
│   ├── raw/                 # source CSVs (git-ignored)
│   └── processed/           # cleaned, analysis-ready extracts
├── docs/
│   ├── 01_business_context.md
│   ├── 02_data_dictionary.md
│   ├── 03_transformation_log.md
│   ├── 04_insights_framework.md
│   ├── 05_eda_methodology.md
│   └── reference/           # assignment brief (PDF)
├── excel/                   # workbook / Power Query transformation notes
├── sql/
│   ├── 01_schema_ddl.sql
│   ├── 02_answer_questions.sql
│   ├── 03_advanced_analysis.sql
│   └── 04_reporting_views.sql
├── powerbi/
│   ├── README.md            # data model + DAX measure library
│   └── *.pbix               # dashboard (built in Power BI Desktop)
├── notebooks/
│   └── 01_eda_ecommerce.ipynb   # Track 2 — exploratory data analysis
├── reports/                 # analytical report (PDF/DOCX) and chart exports
└── scripts/                 # reproducible Python helpers (profiling, model, figures)
```

## 5. Method

1. **Data understanding** — profile every table (row counts, date coverage, nulls, duplicates, cardinality).
2. **Data preparation** — Power Query / Excel cleaning, documented step by step; reproducible audit in `scripts/`.
3. **SQL analysis** — model the tables, answer the 10 required business questions, then go deeper.
4. **Dashboard** — Power BI star schema, KPI cards, trend, product, channel, device and refund views.
5. **Insight generation** — every finding must state the metric, the segment, the size of the gap and the
   commercial action it enables.

### Core KPI definitions

| KPI | Definition |
|-----|------------|
| Total Revenue | `SUM(orders_mav.price_usd)` |
| Total Orders | `COUNT(DISTINCT order_id)` |
| Average Order Value | `Total Revenue / Total Orders` |
| Total Refunds | `SUM(order_item_refunds.refund_amount_usd)` |
| Net Revenue | `Total Revenue − Total Refunds` |
| Website Sessions | `COUNT(DISTINCT website_session_id)` |
| Session-to-Order Conversion | `Total Orders / Website Sessions` |
| Refund Rate (value) | `Total Refunds / Total Revenue` |

## 6. Deliverables

### Track 1 — Data Analytics

- [ ] Cleaned datasets + documented transformation steps
- [ ] SQL script set (schema, 10 business questions, advanced analysis, views)
- [ ] Power BI dashboard (`.pbix`)
- [ ] Analytical report (PDF) with 5–7 business insights and recommendations
- [ ] 5–10 minute dashboard walkthrough video

### Track 2 — Data Science (EDA)

- [ ] Jupyter notebook (`notebooks/01_eda_ecommerce.ipynb`)
- [ ] Python source code (`scripts/eda_common.py`, `scripts/03_eda_visuals.py`)
- [ ] At least six visualisations → **10 produced**, see `reports/exports/figures/`
- [ ] EDA report (PDF)
- [ ] 5–7 evidence-based business insights
- [ ] 5–10 minute presentation video

## 6b. Quick start

```powershell
# 1. place the seven CSVs in data/raw/  (see data/README.md)

# 2. environment
python -m pip install -r requirements.txt

# 3. data quality + model + figures
python scripts/01_profile_data.py     # -> reports/exports/profiling_report.csv
python scripts/02_build_model.py      # -> data/processed/*.csv
python scripts/03_eda_visuals.py      # -> reports/exports/figures/*.png

# 4. narrative analysis
jupyter lab notebooks/01_eda_ecommerce.ipynb
```

The scripts run headless, so the figures can be regenerated without opening a notebook. Control totals
printed by `02_build_model.py` must match `vw_kpi_summary` in SQL and the Power BI KPI cards — any
difference is a modelling bug, not a rounding issue.

## 7. Environment & conventions

- SQL: MySQL 8+ syntax (portable to PostgreSQL with minor type changes).
- Naming: `snake_case`; all deliverables, code comments and documentation in **English**.
- No credentials, API keys or client-identifiable data in this repository.
