# 02 — Data Dictionary & Entity Relationships

> **Status:** preliminary. Field lists below reflect the expected Maven Fuzzy Factory dataset export.
> They must be validated against `maven_fuzzy_factory_data_dictionary.csv` on import, and this document
> updated with the confirmed types, nullability and business rules.

## 1. Entities

### `website_sessions` — one row per website visit

| Field | Type | Description | Notes |
|---|---|---|---|
| `website_session_id` | INT | Session identifier | **PK** |
| `created_at` | DATETIME | Session start timestamp | |
| `user_id` | INT | Visitor identifier | repeat visits share `user_id` |
| `is_repeat_session` | TINYINT | 1 if the visitor had a previous session | 0 = new visitor |
| `utm_source` | VARCHAR | Traffic source (e.g. `gsearch`, `bsearch`, `socialbook`, `direct`) | NULL for direct |
| `utm_campaign` | VARCHAR | Campaign name (e.g. `nonbrand`, `brand`, `brand_search`) | |
| `utm_content` | VARCHAR | Ad/content variant (e.g. `g_ad_1`, `b_ad_2`) | |
| `device_type` | VARCHAR | `desktop` / `mobile` | |
| `http_referer` | VARCHAR | Referring URL | |

### `website_pageviews` — one row per pageview

| Field | Type | Description | Notes |
|---|---|---|---|
| `website_pageview_id` | INT | Pageview identifier | **PK** |
| `created_at` | DATETIME | Pageview timestamp | |
| `website_session_id` | INT | Session the pageview belongs to | **FK → website_sessions** |
| `pageview_url` | VARCHAR | URL/path viewed | landing page, product page, `/cart`, `/thank-you` … |

### `orders` (`orders_mav`) — one row per order

| Field | Type | Description | Notes |
|---|---|---|---|
| `order_id` | INT | Order identifier | **PK** |
| `created_at` | DATETIME | Order timestamp | |
| `website_session_id` | INT | Session that produced the order | **FK → website_sessions** |
| `user_id` | INT | Customer identifier | **FK → website_sessions.user_id** |
| `primary_product_id` | INT | First product in the order | **FK → products** |
| `items_purchased` | INT | Units in the order | |
| `price_usd` | DECIMAL | Gross order value | revenue driver |
| `cogs_usd` | DECIMAL | Cost of goods sold | enables gross margin |

### `order_items` — one row per line item

| Field | Type | Description | Notes |
|---|---|---|---|
| `order_item_id` | INT | Line item identifier | **PK** |
| `created_at` | DATETIME | Creation timestamp | |
| `order_id` | INT | Parent order | **FK → orders** |
| `product_id` | INT | Product sold | **FK → products** |
| `is_primary_item` | TINYINT | 1 if first item of the order | |
| `price_usd` | DECIMAL | Line revenue | |
| `cogs_usd` | DECIMAL | Line cost | |

### `order_item_refunds` — one row per refunded line item

| Field | Type | Description | Notes |
|---|---|---|---|
| `order_item_refund_id` | INT | Refund identifier | **PK** |
| `created_at` | DATETIME | Refund timestamp | may fall in a later month than the order |
| `order_item_id` | INT | Refunded line item | **FK → order_items** |
| `order_id` | INT | Parent order | **FK → orders** |
| `refund_amount_usd` | DECIMAL | Refunded value | negative cash flow |

### `products` — one row per product

| Field | Type | Description | Notes |
|---|---|---|---|
| `product_id` | INT | Product identifier | **PK** |
| `created_at` | DATETIME | Launch date | |
| `product_name` | VARCHAR | Product name | **no category field in the source** |

## 2. Relationships

```
website_sessions 1 ──── n website_pageviews
        │ 1
        │
        │ n
      orders 1 ──── n order_items 1 ──── n order_item_refunds
        │ n                    │ n
        └──────── n products ──┘
```

- `website_sessions` is the **traffic spine**: every order must resolve to a session.
- `orders` → `order_items` is the **only** way to analyse baskets; `orders.primary_product_id` captures
  only the first product.
- `order_item_refunds` joins at line-item level, so product-level refund rates are computable.
- A session with no order = non-converting session. This is the denominator of the conversion rate.

## 3. Data quality checks to run on import

| Check | Table | Rule |
|---|---|---|
| Duplicate primary keys | all | `COUNT(id) = COUNT(DISTINCT id)` |
| Orphan foreign keys | pageviews, orders, order_items, refunds | every FK exists in its parent table |
| Date coverage | all | min/max `created_at`, no future dates |
| Refund ≤ line value | refunds vs order_items | `refund_amount_usd ≤ price_usd` |
| Refund date ≥ order date | refunds vs orders | temporal consistency |
| Impossible values | orders, order_items | `price_usd > 0`, `items_purchased ≥ 1`, `cogs_usd ≤ price_usd` |
| Unmapped traffic | website_sessions | `utm_source` NULL ⇒ direct traffic, documented not deleted |
| Device/source domains | website_sessions | low-cardinality check, no typos/variants |

## 4. Known modelling constraints

- **No product category field.** The brief asks for "product categories or product types, where
  available". Only `product_name` exists, so the category dimension will be derived manually
  (e.g. by product launch generation / price band) and the derivation must be documented.
- **No marketing spend.** Channel efficiency is expressed as conversion rate and revenue per session.
- **Session-level, not customer-level.** `user_id` allows repeat-behaviour analysis but not full
  customer lifetime modelling.
