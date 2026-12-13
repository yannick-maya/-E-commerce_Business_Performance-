-- ============================================================================
-- 02_answer_questions.sql
-- The ten required business questions (Assignment — Track 1, Task 2)
--
-- Conventions
--   * Every query starts from the correct grain. Revenue is always taken from
--     ONE table (orders or order_items), never from a join of both, to avoid
--     fan-out double counting.
--   * Refunds are reported gross (revenue) and separately (refund value) so
--     management can see both the top line and the leakage.
--   * Comment each result with the business reading, not just the number.
-- ============================================================================

USE maven_fuzzy_factory;

-- ---------------------------------------------------------------------------
-- Q1. Total number of unique orders
-- ---------------------------------------------------------------------------
SELECT COUNT(DISTINCT order_id) AS total_orders
FROM orders;

-- ---------------------------------------------------------------------------
-- Q2. Total revenue generated
--    Gross revenue = sum of order value. Refunds are excluded here and
--    quantified in Q8 so that both figures stay auditable.
-- ---------------------------------------------------------------------------
SELECT
    ROUND(SUM(price_usd), 2)          AS gross_revenue_usd,
    ROUND(SUM(cogs_usd), 2)           AS total_cogs_usd,
    ROUND(SUM(price_usd - cogs_usd), 2) AS gross_profit_usd
FROM orders;

-- ---------------------------------------------------------------------------
-- Q3. Five products generating the highest revenue
--    Revenue at line-item grain, which is the only grain that attributes
--    money to the product actually sold.
-- ---------------------------------------------------------------------------
SELECT
    p.product_id,
    p.product_name,
    COUNT(DISTINCT i.order_id)   AS orders_containing_product,
    COUNT(*)                     AS units_sold,
    ROUND(SUM(i.price_usd), 2)   AS revenue_usd,
    ROUND(100 * SUM(i.price_usd) / (SELECT SUM(price_usd) FROM order_items), 2) AS pct_of_total_revenue
FROM order_items i
JOIN products p USING (product_id)
GROUP BY p.product_id, p.product_name
ORDER BY revenue_usd DESC
LIMIT 5;

-- ---------------------------------------------------------------------------
-- Q4. Product type performance
--    The source has no category field. Two defensible derivations are provided:
--    (a) launch generation — products were released in successive cohorts, and
--        newer cohorts carry higher price points;
--    (b) price band — a proxy for product tier.
--    The chosen derivation must be documented in the report.
-- ---------------------------------------------------------------------------
SELECT
    p.product_id,
    p.product_name,
    r.price_usd                       AS list_price_usd,
    CASE
        WHEN r.price_usd <  50 THEN 'Entry (< $50)'
        WHEN r.price_usd < 100 THEN 'Core ($50–$99)'
        ELSE                        'Premium ($100+)'
    END                               AS price_band,
    COUNT(DISTINCT r.order_id)        AS orders,
    ROUND(SUM(r.price_usd), 2)        AS revenue_usd
FROM order_items r
JOIN products p USING (product_id)
GROUP BY p.product_id, p.product_name, r.price_usd
ORDER BY price_band, revenue_usd DESC;

-- Same idea aggregated at band level, for the dashboard
SELECT
    CASE
        WHEN i.price_usd <  50 THEN 'Entry (< $50)'
        WHEN i.price_usd < 100 THEN 'Core ($50–$99)'
        ELSE                        'Premium ($100+)'
    END                               AS price_band,
    COUNT(DISTINCT i.order_id)        AS orders,
    ROUND(SUM(i.price_usd), 2)        AS revenue_usd,
    ROUND(100 * SUM(i.price_usd) / (SELECT SUM(price_usd) FROM order_items), 2) AS pct_of_revenue
FROM order_items i
GROUP BY price_band
ORDER BY revenue_usd DESC;

-- ---------------------------------------------------------------------------
-- Q5. Marketing sources generating the most website sessions
--    NULL utm_source is not a data error: it is direct traffic. It is labelled
--    explicitly rather than dropped.
-- ---------------------------------------------------------------------------
SELECT
    COALESCE(utm_source, 'direct')            AS traffic_source,
    COUNT(DISTINCT website_session_id)        AS sessions,
    ROUND(100 * COUNT(DISTINCT website_session_id)
          / (SELECT COUNT(DISTINCT website_session_id) FROM website_sessions), 2) AS pct_of_sessions
FROM website_sessions
GROUP BY traffic_source
ORDER BY sessions DESC;

-- ---------------------------------------------------------------------------
-- Q6. Device type generating the most website traffic
-- ---------------------------------------------------------------------------
SELECT
    device_type,
    COUNT(DISTINCT website_session_id) AS sessions,
    COUNT(DISTINCT user_id)            AS unique_users,
    ROUND(100 * COUNT(DISTINCT website_session_id)
          / (SELECT COUNT(DISTINCT website_session_id) FROM website_sessions), 2) AS pct_of_sessions
FROM website_sessions
GROUP BY device_type
ORDER BY sessions DESC;

-- ---------------------------------------------------------------------------
-- Q7. Session-to-order conversion rate
--    Denominator = all sessions. Numerator = sessions that produced at least
--    one order (NOT order count: an order may belong to a session that already
--    counted). The two variants are both shown because they answer different
--    questions: "how many sessions convert" vs "how many orders per session".
-- ---------------------------------------------------------------------------
SELECT
    (SELECT COUNT(DISTINCT website_session_id) FROM website_sessions) AS total_sessions,
    (SELECT COUNT(DISTINCT website_session_id) FROM orders)           AS converting_sessions,
    (SELECT COUNT(DISTINCT order_id) FROM orders)                     AS total_orders,
    ROUND(100 * (SELECT COUNT(DISTINCT website_session_id) FROM orders)
              / (SELECT COUNT(DISTINCT website_session_id) FROM website_sessions), 2) AS conversion_rate_pct,
    ROUND((SELECT COUNT(DISTINCT order_id) FROM orders) * 1.0
              / (SELECT COUNT(DISTINCT website_session_id) FROM website_sessions), 3) AS orders_per_session;

-- ---------------------------------------------------------------------------
-- Q8. Total number and value of refunds
-- ---------------------------------------------------------------------------
SELECT
    COUNT(DISTINCT order_item_refund_id) AS refund_events,
    COUNT(DISTINCT order_id)             AS orders_with_refund,
    ROUND(SUM(refund_amount_usd), 2)     AS total_refund_usd,
    ROUND(100 * SUM(refund_amount_usd) / (SELECT SUM(price_usd) FROM orders), 2) AS refund_rate_pct_of_revenue,
    ROUND(SUM(refund_amount_usd) / COUNT(DISTINCT order_item_refund_id), 2)      AS avg_refund_usd
FROM order_item_refunds;

-- ---------------------------------------------------------------------------
-- Q9. Months with the highest and lowest revenue
--    Two blocks: the full monthly series, then the extremes.
-- ---------------------------------------------------------------------------
SELECT
    DATE_FORMAT(o.created_at, '%Y-%m')            AS month,
    COUNT(DISTINCT o.order_id)                    AS orders,
    ROUND(SUM(o.price_usd), 2)                    AS revenue_usd,
    ROUND(AVG(o.price_usd), 2)                    AS avg_order_value_usd
FROM orders o
GROUP BY month
ORDER BY month;

WITH monthly AS (
    SELECT
        DATE_FORMAT(created_at, '%Y-%m') AS month,
        SUM(price_usd)                   AS revenue_usd
    FROM orders
    GROUP BY month
)
SELECT 'highest' AS extreme, month, ROUND(revenue_usd, 2) AS revenue_usd FROM monthly ORDER BY revenue_usd DESC LIMIT 1;

WITH monthly AS (
    SELECT
        DATE_FORMAT(created_at, '%Y-%m') AS month,
        SUM(price_usd)                   AS revenue_usd
    FROM orders
    GROUP BY month
)
SELECT 'lowest' AS extreme, month, ROUND(revenue_usd, 2) AS revenue_usd FROM monthly ORDER BY revenue_usd ASC LIMIT 1;

-- ---------------------------------------------------------------------------
-- Q10. Average order value (AOV)
-- ---------------------------------------------------------------------------
SELECT
    COUNT(DISTINCT order_id)     AS total_orders,
    ROUND(SUM(price_usd), 2)     AS gross_revenue_usd,
    ROUND(AVG(price_usd), 2)     AS avg_order_value_usd,
    ROUND(MIN(price_usd), 2)     AS min_order_value_usd,
    ROUND(MAX(price_usd), 2)     AS max_order_value_usd,
    ROUND(STDDEV_SAMP(price_usd), 2) AS order_value_stddev_usd
FROM orders;
