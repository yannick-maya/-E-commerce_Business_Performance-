# 05 — EDA Methodology (Track 2)

Maps every requirement of the Data Science track to a concrete cell in
`notebooks/01_eda_ecommerce.ipynb` and a figure in `reports/exports/figures/`.

## 1. Requirement traceability

### Task 1 — Data exploration

| Requirement | Where | Output |
|---|---|---|
| Load the datasets into Python | §1.1 | `audit` table: rows, columns, date range, null cells |
| Examine shape, columns and data types | §1.2 | per-table dtype / null report |
| Identify missing values and duplicates | §1.2, §1.3 | null counts, duplicate primary keys |
| Investigate relationships between datasets | §1.4, §2 | orphan FK check, three-fact model |
| Clean and prepare the data | §1.5, §2 | documented rules C1–C9, control totals |

### Task 2 — Exploratory data analysis

| # | Required question | Notebook section | Figure |
|---|---|---|---|
| 1 | How does revenue change over time? | §4 | `fig_01_revenue_trend.png` |
| 2 | Which products generate the highest sales? | §5 | `fig_02_top_products.png` |
| 3 | Patterns in customer purchasing behaviour | §6 | `fig_08_purchase_behaviour.png` + weekday/hour heatmap |
| 4 | Which channels attract the most sessions? | §7 | `fig_03_channel_mix.png` |
| 5 | Mobile vs desktop traffic | §8 | `fig_04_device_gap.png` |
| 6 | Proportion of sessions resulting in orders | §9 | funnel table |
| 7 | Products with the highest refund activity | §10 | `fig_07_refund_concentration.png` |
| 8 | New vs returning sessions | §11 | `fig_06_visitor_type.png` |

### Task 3 — Statistical analysis and visualisation

| Requirement | Where | Method |
|---|---|---|
| Descriptive statistics | §3 | describe() on order value, basket, pageview depth |
| Website traffic vs orders relationship | §12.1 | Pearson + Spearman on monthly series |
| Sales performance across periods | §12.2 | early / middle / late window comparison |
| Product sales vs refunds relationship | §12.3 | scatter + refund rate per product |
| At least six meaningful visualisations | §4–§14 | **10 figures** produced |

### Task 4 — Interpretation

§15: findings table, hypothesis log (H1–H7) with verdicts, limitations.

## 2. Figure inventory

| File | Question answered | Chart type | Why this chart |
|---|---|---|---|
| `fig_01_revenue_trend.png` | Revenue over time | stacked bars + line | shows gross vs refunds vs orders on one timeline |
| `fig_02_top_products.png` | Product ranking | horizontal bar | readable product names, concentration visible |
| `fig_03_channel_mix.png` | Channel traffic vs quality | paired bars | separates volume from conversion |
| `fig_04_device_gap.png` | Device gap | grouped bars | compares share of sessions, share of revenue, CVR |
| `fig_05_funnel.png` | Conversion funnel | bars + drop labels | localises the leak, not just its size |
| `fig_06_visitor_type.png` | New vs returning | 3-panel bars | rate, value and revenue per session together |
| `fig_07_refund_concentration.png` | Refund cost | bars | labels carry absolute refund value |
| `fig_08_purchase_behaviour.png` | Order value / basket | histogram + bar | distribution shape before choosing an average |
| `fig_09_traffic_vs_revenue.png` | Traffic → revenue | scatter + fit | shows whether growth is linear in traffic |
| `fig_10_refund_lag.png` | Refund timing | histogram | quantifies cash-timing exposure |

## 3. Statistical choices and caveats

- **Correlation on monthly data** uses a very small number of points. It is reported as directional
  evidence, never as proof of causality, and always beside the scatter plot.
- **Both Pearson and Spearman** are shown: Pearson can be dominated by one extreme month, Spearman
  protects against that.
- **No significance testing on segments** (device, channel) by default: with a short history the
  assumption of independent observations is weak. If a test is added, use a two-proportion z-test and
  report the confidence interval, not only the p-value.
- **Averages are always paired with dispersion** (`std`, min, max) because AOV alone hides a bimodal
  customer base.
- **Refund lag** uses `DATEDIFF(refund_date, order_date)`; negative values indicate a data-quality issue
  and are reported, not silently dropped.

## 4. Reproducibility

| Artefact | Command |
|---|---|
| Profiling report | `python scripts/01_profile_data.py` |
| Star-schema extracts | `python scripts/02_build_model.py` |
| All figures (headless) | `python scripts/03_eda_visuals.py` |
| Narrative analysis | open `notebooks/01_eda_ecommerce.ipynb`, run all |

The notebook and the scripts import the same `scripts/eda_common.py`, so a figure produced in one place
is byte-comparable in intent with the other. Control totals printed by `02_build_model.py` must equal
`vw_kpi_summary` in SQL and the Power BI KPI cards.
