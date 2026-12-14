# Reports

Deliverable: **Analytical Report (PDF)**, 8–12 pages, plus 5–7 business insights.

## Structure

| Section | Content | Length |
|---|---|---|
| 1. Executive summary | 6 KPIs, 3 headline findings, 3 recommendations | 1 page |
| 2. Business context & objectives | from `docs/01_business_context.md` | 1 page |
| 3. Data & method | sources, grain, cleaning decisions, limitations | 1–2 pages |
| 4. Performance overview | revenue trend, orders, AOV, net revenue | 2 pages |
| 5. Product performance | top products, price band, basket, refunds by product | 1–2 pages |
| 6. Traffic & conversion | channels, devices, visitor type, funnel | 2 pages |
| 7. Refunds | value, rate, concentration, lag | 1 page |
| 8. Insights & recommendations | 5–7 findings using the template in `docs/04_insights_framework.md` | 2 pages |
| 9. Limitations & next steps | incl. what a cost data feed would unlock | 1 page |
| Appendix | SQL extracts, KPI definitions, transformation log reference | as needed |

## Writing rules

- Lead with the decision, then the evidence. No methodology narrative before the first finding.
- One chart per page section minimum; every chart has a title that states the conclusion.
- Currency in USD, one decimal for percentages, thousand separators everywhere.
- No screenshot of a dashboard as a substitute for an analysis.

## Assets

| File | Status |
|---|---|
| `reports/E-commerce_Business_Performance_Report.pdf` | delivered (18 pages, generated from DOCX via Word COM) |
| `reports/exports/` | chart images and CSV extracts used in the report |
| Dashboard walkthrough video (5–10 min) | external link in the root README |

## Export convention

Charts exported at 300 dpi, named `fig_<section>_<topic>.png`, and referenced in the report by the same
name to keep the audit trail traceable.
