# 06 — Key Findings & Recommendations

**Period analysed:** 19 Mar 2012 → 19 Mar 2015 (37 months)
**Source:** `data/processed/` built by `scripts/02_build_model.py`, verified by `scripts/03_business_answers.py`
**Baseline KPIs:** 32,313 orders · $1,938,509.75 gross revenue · $85,338.69 refunds (4.40%) ·
$1,853,171.06 net revenue · AOV $59.99 · 472,871 sessions · 6.83% conversion

All figures below are reproducible from the exports in `reports/exports/`.

---

## F1 — Mobile is the single largest revenue opportunity

**Finding.** Mobile represents 30.8% of sessions but only 14.1% of revenue.

**Evidence.**

| Device | Sessions | Orders | CVR | AOV | Revenue / session |
|---|---:|---:|---:|---:|---:|
| Desktop | 327,027 | 27,805 | 8.50% | $59.91 | $5.09 |
| Mobile | 145,844 | 4,508 | 3.09% | $60.50 | $1.87 |

The average order value is identical — the loss is **pure conversion**, not willingness to pay. The gap
is structural and widening: in 2012 mobile converted at 1.47% vs desktop 5.05% (3.6 pp gap); in 2015,
3.50% vs 10.59% (7.1 pp gap). Meanwhile mobile's share of sessions grew.

**Magnitude.** Closing half the gap would add ~3,950 orders ≈ **$239k revenue** (+12% of total).
Closing it fully would add ~$477k (+25%) — that is the theoretical ceiling, not a forecast.

**Implication.** Acquisition keeps pushing mobile traffic into a funnel that converts at 36% of the
desktop rate. Every additional mobile session has a third of the value of a desktop one.

**Action.** Treat mobile checkout as the #1 product priority: instrument the mobile funnel separately,
test a simplified cart/billing flow, and hold mobile paid spend flat until CVR improves.
**Owner:** Product / Growth. **Measure:** mobile CVR, reviewed monthly.

---

## F2 — One landing page converts at a third of the others

**Finding.** `/lander-3` converts at 3.3–3.4% every year, against 7.1–8.0% for `/home` and 10.0% for
`/lander-5`.

**Evidence.** Stable across years, so this is a page effect, not a period effect:

| Landing page | 2013 CVR | 2014 CVR | 2015 CVR |
|---|---:|---:|---:|
| `/lander-5` | — | 10.0% | 10.0% |
| `/lander-2` | 7.2% | 8.2% | — |
| `/home` | 7.1% | 7.7% | 8.0% |
| `/lander-3` | 3.4% | 3.3% | 3.4% |

**Magnitude.** `/lander-3` received 69,969 sessions and converted them at an average order value of $61.83.
Bringing it to the `/home` rate (6.9%) would have produced ~2,490 additional orders; at the `/lander-2`
rate (7.7%) ~3,065. That is **$154k–$190k of gross revenue** left on the page over the period, and it is
the cheapest revenue in the dataset because the sessions are already paid for.

**Implication.** The same traffic, the same offer, half the conversion. This is a messaging/UX defect
on a high-volume page, and it is the cheapest revenue in the dataset.

**Action.** Kill or rebuild `/lander-3`; A/B test its copy and offer against `/lander-2`/`/lander-5`
before restoring traffic. Audit the campaign driving traffic to it.
**Owner:** Marketing / Web. **Measure:** CVR by landing page, weekly.

---

## F3 — 45% of visitors never see the catalogue, and 76% buy a single item

**Finding.** 230,534 of 421,956 tracked sessions (54.6%) reach `/products`; 45% never browse the
catalogue. As a result, 24,601 of 32,313 orders (76.1%) contain a single item.

**Evidence.**

- Funnel: Landing 100% → `/products` 54.6% → product detail 43.6% → cart 19.6% → confirmation 6.6%.
- Basket size: 76.1% one item, 23.9% two items. No order above two items.
- Cross-sell pairs: Mr. Fuzzy + Hudson River Mini Bear = 3,142 orders; Mr. Fuzzy + Birthday Sugar Panda
  = 2,036 orders. The demand for bundles already exists.
- Detail → cart is the steepest single drop: 55.1% of product-page viewers never reach the cart.

**Magnitude.** Lifting the two-item basket share by 5 pp adds roughly 1,600 items; at the $48.43 average
item value that is **$78k of gross revenue**, without a single additional session.

**Implication.** Landers push traffic straight to a product page, bypassing discovery. The business is
running a one-product-per-visit model and leaving bundle revenue unused.

**Action.** Add cross-sell modules on the product page using the pairs above (they are data-driven, not
intuited); test a catalogue step for high-intent traffic; review the product → cart step for friction.
**Owner:** Merchandising / Product. **Measure:** items per order, cart-add rate.

---

## F4 — Revenue and refund cost are both concentrated in one product

**Finding.** Mr. Fuzzy generates 62.5% of revenue and 72.5% of all refund value.

**Evidence.**

| Product | Revenue | Share | Refund rate | Refund value |
|---|---:|---:|---:|---:|
| The Original Mr. Fuzzy | $1,211,058 | 62.5% | 5.11% | $61,838 |
| The Forever Love Bear | $347,702 | 17.9% | 2.23% | $7,739 |
| The Birthday Sugar Panda | $229,260 | 11.8% | **6.04%** | $13,843 |
| The Hudson River Mini Bear | $150,490 | 7.8% | 1.28% | $1,919 |

**Sub-finding — an identified quality incident.** Mr. Fuzzy's refund rate jumped to **13.8% in August
2014** and **13.3% in September 2014**, against a 2014 median of 3.8%, then returned to 2.5% in October.
The excess refund cost is **$9,741 over two months** — a batch or fulfilment problem, not a pricing one.

**Implication.** The flagship product carries both the revenue and the operational risk: a quality
event there costs 13× more than the same event on any other product. The Panda is the structurally
weakest product (6.04% refund) and should not be scaled.

**Action.** Make Mr. Fuzzy a formal single-point-of-failure risk in the operational plan; investigate
the Aug–Sep 2014 batch and record the root cause; quality-gate the Birthday Sugar Panda before any
promotion. **Owner:** Operations / Supply. **Measure:** refund rate by product, monthly.

---

## F5 — Growth is real, but it is Q4-dependent

**Finding.** Revenue grew 8.3× between the 2012 part-year and 2014 ($129k → $1.08M), and 2.7× in 2014
alone. Between 2013 and 2014 all three levers moved: sessions ×2.07, conversion 6.60% → 7.22%, and AOV
$52.81 → $63.80.

**Evidence.**

| Year | Orders | Revenue | AOV | CVR | Revenue / session |
|---|---:|---:|---:|---:|---:|
| 2012 (partial) | 2,586 | $129,274 | $49.99 | 4.14% | $2.07 |
| 2013 | 7,447 | $393,248 | $52.81 | 6.60% | $3.49 |
| 2014 | 16,860 | $1,075,612 | $63.80 | 7.22% | $4.61 |
| 2015 (Q1) | 5,420 | $340,376 | $62.80 | 8.44% | $5.30 |

November and December produce **25.7% of 2013–2014 revenue across 16.7% of the months** (1.54× over-index),
and Q4 as a whole produces **35.4% against a 25% share of the calendar** (1.42×). On a monthly index
(2013–2014 average = 100) December reaches 166 and November 143, while January falls to 63 and February
to 76: the trough is the first quarter, not spring. Q1 2015 is still **+78.4% on Q1 2014**, so the
February–March dip is seasonal, not a reversal.

**Implication.** The business is healthy but has a narrow peak: capacity, stock and cash planning must
be built around Q4, while the Q1–Q2 trough is where promotions and retention campaigns earn the most.

**Action.** Plan inventory and support capacity on Q4 seasonality; run Q1–Q2 campaigns off the returning
base rather than discounting new acquisition. **Owner:** Management / Finance.

---

## F6 — Channel quality differs more than channel volume

**Finding.** Paid search dominates, but two segments buy traffic that does not convert.

**Evidence.**

| Source | Sessions | Session share | Revenue share | CVR | Revenue / session |
|---|---:|---:|---:|---:|---:|
| gsearch | 316,035 | 66.8% | 65.8% | 6.75% | $4.04 |
| direct | 83,328 | 17.6% | 19.2% | 7.34% | $4.46 |
| bsearch | 62,823 | 13.3% | 13.9% | 7.19% | $4.28 |
| socialbook | 10,685 | 2.3% | 1.2% | 3.21% | $2.08 |

Campaign level: `brand` 7.79% CVR, `nonbrand` 6.71%, `desktop_targeted` 5.15%, and **`pilot` 1.08% on
5,095 sessions** (55 orders). Mobile social converts at **0.83%**.

Direct traffic over-indexes on revenue (+1.54 pp), meaning brand demand is under-measured — it arrives
as "direct" because it is not tagged.

**Implication.** Budget is not misallocated by channel so much as by *segment*: social and the pilot
campaign consume sessions with a third of the average value.

**Action.** Pause or re-scope `pilot` and mobile social; tag brand campaigns so direct traffic can be
attributed; evaluate channels on revenue per session, not on sessions.
**Owner:** Marketing. **Measure:** CVR and revenue per session by campaign.

---

## F7 — Returning visitors are more valuable and growing, but untreated

**Finding.** Returning visitors convert better and spend more per session, and their share of traffic is
rising fast.

**Evidence.**

| Visitor type | Sessions | CVR | AOV | Revenue / session |
|---|---:|---:|---:|---:|
| New | 394,318 | 6.64% | $59.86 | $3.97 |
| Returning | 78,553 | 7.83% | $60.54 | $4.74 |

Returning share of sessions: 9.5% (2012) → 14.6% (2013) → 18.0% (2014) → **22.1% (2015)**.

**Implication.** Returning sessions are 18% more productive than new ones, and the base is compounding
without any visible retention programme. This is the cheapest growth available — it requires no
acquisition spend.

**Action.** Build a lightweight retention loop (post-purchase email, new-product alerts, a returning-user
landing experience). Instrument returning-session CVR as a standing KPI.
**Owner:** CRM / Marketing. **Measure:** returning share and returning revenue per session.

---

## Hypothesis log

| # | Hypothesis | Verdict |
|---|---|---|
| H1 | Growth driven by AOV rather than volume | **Partially rejected** — both rose; AOV +27.6% and orders ×2.3 in 2014 alone |
| H2 | Non-brand search dominates traffic but under-converts | **Rejected** — nonbrand CVR 6.71% vs brand 7.79%, only a 1.1 pp gap |
| H3 | Mobile over-indexes on traffic, under-indexes on revenue | **Confirmed** — 30.8% of sessions, 14.1% of revenue |
| H4 | Revenue and refunds concentrated in one product | **Confirmed** — 62.5% of revenue, 72.5% of refunds |
| H5 | Returning visitors convert better and are under-invested in | **Confirmed** — +1.19 pp CVR, +19% revenue/session |
| H6 | The funnel leaks at product → cart | **Confirmed** — 44.9% step conversion, the steepest drop after discovery |
| H7 | Refund value grows faster than revenue | **Rejected overall, confirmed locally** — rate fell 6.88% → 3.31%, but spiked to 13.5% on Mr. Fuzzy in Aug–Sep 2014 |

## Data limitations to disclose

1. **Pageview coverage:** 421,956 of 472,871 sessions (89.2%) have pageviews; 27,972 sessions reach the
   confirmation page against 32,313 orders (86.6%). Funnel rates use the tracked denominator.
2. **No marketing spend** → no CAC/ROAS. Channel value is measured per session.
3. **No product category field** → `price_band` and launch cohort are derived proxies.
4. **Partial months** (2012-03, 2015-03) are excluded from best/worst-month and seasonality conclusions.
5. **Mobile gap is partly behavioural** (intent differs by device). The recommendation is a controlled
   mobile checkout test, not an assumption that the full 2.75× gap is addressable.
