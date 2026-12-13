# 01 — Business Context & Scope

## 1. Company

**Maven Fuzzy Factory** is an online retailer that sells a small catalogue of products through its own
website. Acquisition is driven by paid campaigns (utm-tagged traffic), organic search and direct visits.

The business is **traffic-driven**: management invests in marketing to generate sessions, and revenue is
the residual of how well those sessions are converted. Performance therefore has two distinct levers:

- **Acquisition** — how many sessions, at what cost of effort, from which source/device.
- **Conversion** — what share of sessions become orders, of what value, and how much of that value survives.

## 2. Business problem

Management cannot currently answer, with evidence:

- whether revenue growth is real or merely seasonal noise;
- which products and channels deserve more budget;
- which traffic is expensive to acquire but does not convert;
- how much revenue is eroded by refunds and on which products.

Without those answers, budget allocation is based on intuition, and underperforming segments keep
consuming acquisition effort.

## 3. Project objectives

1. Establish a single, trusted view of revenue, orders, AOV, sessions, conversion and refunds.
2. Identify the products, channels and devices that create (or destroy) commercial value.
3. Quantify the gap between traffic and revenue — i.e. the conversion and refund leaks.
4. Translate findings into prioritised, costed recommendations for management.

## 4. Scope

**In scope**

- All six operational tables plus the data dictionary.
- Historical analysis of revenue, orders, products, traffic sources, devices, sessions and refunds.
- Descriptive and diagnostic analytics (what happened, why, where).
- Dashboard, SQL scripts, report and recommendations.

**Out of scope**

- Prescriptive/predictive modelling (covered by the other tracks).
- Marketing cost / ROAS analysis — no spend data is supplied. Channel efficiency is therefore measured
  in **conversion and revenue per session**, not return on ad spend.
- Customer-level PII analysis; identifiers are used for aggregation and repeat-behaviour only.

## 5. Stakeholders and what they need

| Stakeholder | Decision they must make | Metric they will look at |
|---|---|---|
| CEO / Management | Where to grow next quarter | Revenue trend, net revenue, AOV |
| Marketing lead | Which channel/device to fund or fix | Sessions, conversion rate by source |
| Merchandising | Which products to push or retire | Revenue and units by product, refund rate |
| Operations | Which products cause refund cost | Refund value, refund rate by product |
| Product / Growth | Where the funnel breaks | Pageview path to order, bounce sessions |

## 6. Success criteria

- Every KPI is reproducible from the raw data with a documented query.
- Each insight names the segment, the size of the gap in currency or percentage points, and the action.
- Dashboard answers the six decision questions in section 2 without further ad-hoc querying.

## 7. Assumptions and constraints

- One order = one transaction; `orders_mav.price_usd` is the gross order value before refunds.
- Refunds are recorded against line items, so refund analysis is possible at product level.
- `orders_mav` carries the primary product only; full basket composition requires `order_items`.
- Data covers a limited historical window; seasonal conclusions are indicative, not statistically robust.
- No marketing spend data → no CAC, ROAS or LTV calculations.
