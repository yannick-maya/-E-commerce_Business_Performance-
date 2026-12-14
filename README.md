# E-commerce Business Performance & Customer Behaviour Analysis

**Client:** Maven Fuzzy Factory (fictional e-commerce company)
**Programme:** AnalystLab Africa — Experience Lab Internship, Week 2
**Track:** Data Analytics (Excel · SQL · Power BI)
**Status:** Analysis complete · Power BI dashboard and final report pending

---

## 1. Headline results

Period analysed: **19 Mar 2012 → 19 Mar 2015** (37 months, 6 tables, 1.6 M rows).

| KPI | Value |
|---|---:|
| Total orders | **32,313** |
| Gross revenue | **$1,938,509.75** |
| Total refunds | **$85,338.69** (4.40% of revenue) |
| Net revenue | **$1,853,171.06** |
| Average order value | **$59.99** |
| Website sessions | **472,871** |
| Session-to-order conversion | **6.83%** |

**The seven findings**, with evidence, magnitude and actions, are in
[`docs/06_key_findings.md`](docs/06_key_findings.md). In one line each:

1. **Mobile converts at 36% of the desktop rate** (3.09% vs 8.50%) and the gap is widening — ~7,900 orders /
   ~$477k gross revenue at the observed gap (addressable share to be proven by A/B test).
2. **`/lander-3` converts at 3.3% every year** against 7.7–10.0% for the other landing pages — $154k–$190k recoverable on traffic already acquired.
3. **45% of visitors never see the catalogue** and 76% of orders are single-item — bundle demand exists but the flow does not surface it.
4. **One product carries 62.5% of revenue and 72.5% of refunds**, with an identified quality incident in
   Aug–Sep 2014 (refund rate 13.8% / 13.3% vs 3.8% median, ~$9.7k excess).
5. **Growth is real** (2013→2014: sessions ×2.07, CVR 6.60%→7.22%, AOV $52.81→$63.80) but **Q4-heavy**
   (25.7% of 2013–2014 revenue in 16.7% of months; Q1 is the trough).
6. **Channel quality, not volume, is the problem**: `socialbook` at 3.21% CVR and the `pilot` campaign at
   1.08% buy traffic that does not convert.
7. **Returning visitors are 18% more productive per session** and now represent 22.1% of traffic, with no
   visible retention programme.

## 2. Business context

Maven Fuzzy Factory sells online and monetises traffic acquired through paid and organic channels.
Management could not answer three questions: *are we growing, where does the money come from, and where
do we leak value?* Raw traffic is not a business result — this project converts six operational tables
into a decision-ready view of commercial performance.

### Decision questions the analysis answers

| # | Business question | Owner |
|---|---|---|
| 1 | How much revenue and how many orders did we generate? | Finance / Management |
| 2 | Which products and product types drive revenue? | Merchandising |
| 3 | Which channels and devices bring traffic — and which bring *orders*? | Marketing |
| 4 | What share of sessions converts, and where does the funnel drop? | Product / Growth |
| 5 | How much value is lost to refunds, and on which products? | Operations |
| 6 | Is growth driven by volume, price, or mix? | Management |

## 3. Datasets and data quality

Raw files live in `data/raw/` (not versioned — see `data/README.md`).

| File | Rows | Grain | Key |
|---|---:|---|---|
| `website_sessions.csv` | 472,871 | one website session | `website_session_id` |
| `website_pageviews.csv` | 1,048,575 | one pageview | `website_pageview_id` |
| `orders_mav.csv` | 32,313 | one order | `order_id` |
| `order_items.csv` | 40,025 | one line item | `order_item_id` |
| `order_item_refunds.csv` | 1,731 | one refunded line item | `order_item_refund_id` |
| `products.csv` | 4 | one product | `product_id` |
| `maven_fuzzy_factory_data_dictionary.csv` | — | field definitions | — |

Profiling result: **zero duplicate primary keys, zero orphan foreign keys, zero impossible values, zero
unparseable dates.** Three limitations are documented and carried into every conclusion:

1. Pageview tracking covers **89.2%** of sessions (421,956 / 472,871) → funnel rates use the tracked
   denominator, conversion rates use all sessions.
2. No marketing spend data → channel efficiency is measured per session, never as ROAS.
3. No product category field → `price_band` and launch cohort are derived proxies.

Full detail: [`docs/02_data_dictionary.md`](docs/02_data_dictionary.md),
[`docs/03_transformation_log.md`](docs/03_transformation_log.md).

## 4. Repository structure

```
E-commerce_Business_Performance/
├── data/
│   ├── raw/                 # source CSVs (git-ignored)
│   └── processed/           # cleaned, analysis-ready star schema
├── docs/
│   ├── 01_business_context.md
│   ├── 02_data_dictionary.md
│   ├── 03_transformation_log.md
│   ├── 04_insights_framework.md
│   ├── 06_key_findings.md   # the seven insights, with evidence and actions
│   └── reference/           # assignment brief (PDF)
├── excel/                   # workbook layout and Power Query steps
├── sql/
│   ├── 01_schema_ddl.sql
│   ├── 02_answer_questions.sql      # the ten required questions
│   ├── 03_advanced_analysis.sql     # diagnostics behind the findings
│   └── 04_reporting_views.sql       # Power BI / Excel presentation layer
├── powerbi/
│   ├── README.md            # star schema, 5 pages, DAX measure library
│   └── *.pbix               # dashboard (built in Power BI Desktop)
├── reports/
│   ├── exports/             # profiling, quality checks, scorecards, answers
│   └── README.md            # report structure
└── scripts/                 # reproducible Python control layer
```

## 5. Method

1. **Profile** — shapes, types, nulls, duplicates, date coverage, referential integrity.
2. **Prepare** — documented cleaning rules (C1–C10), three-fact model with explicit grain.
3. **Analyse** — SQL schema, the ten required questions, then diagnostics: channel and device scorecards,
   funnel, refund concentration, cross-sell, seasonality.
4. **Visualise** — Power BI star schema driven by the reporting views, not raw tables.
5. **Conclude** — every finding states the metric, the segment, the size of the gap and the action.

### Core KPI definitions

| KPI | Definition |
|---|---|
| Total Revenue | `SUM(orders.price_usd)` |
| Total Orders | `COUNT(DISTINCT order_id)` |
| Average Order Value | `Total Revenue / Total Orders` |
| Total Refunds | `SUM(order_item_refunds.refund_amount_usd)` |
| Net Revenue | `Total Revenue − Total Refunds` |
| Website Sessions | `COUNT(DISTINCT website_session_id)` |
| Session-to-Order Conversion | `Total Orders / Website Sessions` |
| Refund Rate (value) | `Total Refunds / Total Revenue` |

**Grain rule:** revenue is always summed from one table (orders or order_items) and never from a join of
both. Joining orders to order_items before aggregating double-counts order value.

## 6. Quick start

```powershell
python -m pip install -r requirements.txt

python scripts\01_profile_data.py      # data-quality report
python scripts\02_build_model.py       # star schema -> data/processed/
python scripts\03_business_answers.py  # 10 answers + scorecards -> reports/exports/
```

Control totals printed by `02_build_model.py` must match `vw_kpi_summary` (SQL) and the Power BI KPI
cards. Any difference is a modelling bug, not a rounding issue.

## 7. Deliverables

- [x] Cleaning rules documented and reproducible (C1–C10)
- [x] Data-quality report (profiling + integrity checks)
- [x] SQL script set: schema, 10 business questions, diagnostics, reporting views
- [x] Ten business answers, verified against the model
- [x] Seven business insights with evidence, magnitude and owner
- [ ] Power BI dashboard (`.pbix`) — model and DAX library ready in `powerbi/README.md`
- [x] Analytical report (DOCX + PDF, 18 pages) — `reports/E-commerce_Business_Performance_Report.pdf`
- [ ] 5–10 minute dashboard walkthrough video

## 8. Environment & conventions

- SQL: MySQL 8+ (CTEs, window functions). PostgreSQL-compatible with minor type changes.
- Python control layer: pandas, no external services required.
- Naming: `snake_case`; all deliverables, code comments and documentation in English.
- No credentials, API keys or client-identifiable data in this repository.
