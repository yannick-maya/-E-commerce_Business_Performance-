# 04 — Insight Framework

The assignment is graded on business insight, not on query volume. This document fixes the standard an
insight must meet before it enters the report.

## 1. The rule

> **A finding is not an insight until it changes a decision.**

| Level | Example | Verdict |
|---|---|---|
| Observation | "We have 47,000 sessions." | Not an insight |
| Description | "Non-brand search brings 38% of sessions." | Not yet |
| Diagnostic | "Non-brand search brings 38% of sessions but only 22% of revenue; it converts at half the rate of brand search." | Closer |
| **Insight** | "Shifting £X of non-brand budget to brand/retargeting would lift revenue by Y% at constant traffic, because brand traffic converts at 2.1× the rate." | Insight |

Every insight in the report must contain the five elements below.

## 2. Insight template

```
[FINDING]      What the data shows (metric + segment + period).
[EVIDENCE]     The number, its denominator, and the comparison baseline.
[MAGNITUDE]    The size of the gap, in currency, percentage points, or orders.
[IMPLICATION]  What it costs or earns the business if nothing changes.
[ACTION]       The specific decision it enables, with an owner.
```

### Worked example (structure only — figures to be confirmed on data)

- **Finding:** Mobile sessions represent a large share of traffic but convert far below desktop.
- **Evidence:** Mobile CVR vs desktop CVR, over the same period, with session counts shown.
- **Magnitude:** X percentage points of conversion gap ≈ Y orders/month ≈ Z revenue at current AOV.
- **Implication:** Mobile acquisition spend is generating traffic the site cannot monetise.
- **Action:** Prioritise mobile checkout fixes before increasing mobile spend; re-measure CVR in 30 days.

## 3. Hypothesis backlog

Formed from the business context before touching the data. Each hypothesis must be confirmed **or
rejected** in the report — a rejected hypothesis is a valid, valuable result.

> Tested and scored against the real data: see the hypothesis log in
> [`06_key_findings.md`](06_key_findings.md). Two hypotheses were rejected outright.

| # | Hypothesis | Data needed | Test |
|---|---|---|---|
| H1 | Revenue growth is driven by AOV / product mix, not by order volume | orders | decompose revenue = orders × AOV by month |
| H2 | Paid non-brand search dominates traffic but under-converts vs brand/direct | sessions + orders | CVR and revenue/session by source |
| H3 | Mobile traffic is a large share of sessions but a small share of revenue | sessions + orders | CVR and AOV by device |
| H4 | A small number of products carry most revenue and most refund cost | order_items + refunds | Pareto on revenue, refund rate by product |
| H5 | Returning visitors convert better but are under-invested in | sessions | CVR, AOV by visitor type |
| H6 | The funnel leaks at the product → cart step, not acquisition | pageviews | step-to-step funnel conversion |
| H7 | Refund value grows faster than revenue in specific months/products | refunds | refund rate trend, refund lag |

## 4. Prioritisation (impact × confidence)

Only findings that survive this matrix reach the executive summary.

| | High confidence | Low confidence |
|---|---|---|
| **High impact** | Report as primary recommendation | Report as "needs validation", propose a test |
| **Low impact** | Appendix | Do not report |

## 5. Required output per finding

For each of the 5–7 retained insights, the report provides:

1. One-sentence headline (the decision).
2. The supporting visual (one chart, not three).
3. The numbers behind it, with the denominator.
4. The recommended action, the owner, and the expected effect.
5. How success will be measured.

## 6. Anti-patterns to avoid

- Percentages without denominators ("conversion doubled" from 2 to 4 orders).
- Ranking products by revenue when refunds erase the margin.
- Comparing months of unequal length or incomplete months.
- Treating correlation across two time series as causal.
- Recommending "increase marketing" without naming which segment and which constraint.
