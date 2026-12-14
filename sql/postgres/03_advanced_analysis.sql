-- ============================================================================
-- 03_advanced_analysis.sql  —  PostgreSQL 13+ port
-- Diagnostic layer — the analysis that turns the ten standard questions into
-- management-grade insight. Each block supports ONE finding in the report.
--
-- Rule applied throughout: compare segments on RATE and on VALUE, never on
-- volume alone.
-- ============================================================================

-- ---------------------------------------------------------------------------
-- A1. Monthly performance with month-over-month and share-of-total growth
-- ---------------------------------------------------------------------------
WITH monthly AS (
    SELECT
        to_char(created_at, 'YYYY-MM-01') AS month_start,
        COUNT(DISTINCT order_id)          AS orders,
        SUM(price_usd)                    AS revenue_usd,
        AVG(price_usd)                    AS aov_usd
    FROM orders
    GROUP BY month_start
)
SELECT
    month_start,
    orders,
    ROUND(revenue_usd, 2)                                                  AS revenue_usd,
    ROUND(aov_usd, 2)                                                      AS aov_usd,
    ROUND(100 * (revenue_usd - LAG(revenue_usd) OVER (ORDER BY month_start))
              / NULLIF(LAG(revenue_usd) OVER (ORDER BY month_start), 0), 1) AS revenue_mom_pct,
    ROUND(100 * (orders - LAG(orders) OVER (ORDER BY month_start))
              / NULLIF(LAG(orders) OVER (ORDER BY month_start), 0), 1)      AS orders_mom_pct,
    ROUND(100 * revenue_usd / SUM(revenue_usd) OVER (), 2)                 AS pct_of_total_revenue,
    ROUND(SUM(revenue_usd) OVER (ORDER BY month_start), 2)                 AS cumulative_revenue_usd
FROM monthly
ORDER BY month_start;

-- ---------------------------------------------------------------------------
-- A2. Funnel drop-off by stage
--     DENOMINATOR WARNING: pageviews exist for 421,956 of 472,871 sessions
--     (89.2%). Funnel rates below are computed on tracked sessions only.
-- ---------------------------------------------------------------------------
WITH session_stage AS (
    SELECT
        s.website_session_id,
        MAX(CASE WHEN p.pageview_url IN ('/home','/lander-1','/lander-2','/lander-3','/lander-4','/lander-5')
                 THEN 1 ELSE 0 END) AS reached_landing,
        MAX(CASE WHEN p.pageview_url = '/products' THEN 1 ELSE 0 END) AS reached_listing,
        MAX(CASE WHEN p.pageview_url IN ('/the-original-mr-fuzzy','/the-forever-love-bear',
                                         '/the-birthday-sugar-panda','/the-hudson-river-mini-bear')
                 THEN 1 ELSE 0 END) AS reached_detail,
        MAX(CASE WHEN p.pageview_url = '/cart' THEN 1 ELSE 0 END) AS reached_cart,
        MAX(CASE WHEN p.pageview_url = '/shipping' THEN 1 ELSE 0 END) AS reached_shipping,
        MAX(CASE WHEN p.pageview_url IN ('/billing','/billing-2') THEN 1 ELSE 0 END) AS reached_billing,
        MAX(CASE WHEN p.pageview_url = '/thank-you-for-your-order' THEN 1 ELSE 0 END) AS reached_confirmation
    FROM website_sessions s
    JOIN website_pageviews p USING (website_session_id)
    GROUP BY s.website_session_id
),
funnel AS (
    SELECT
        COUNT(*)                 AS tracked_sessions,
        SUM(reached_landing)     AS stage_landing,
        SUM(reached_listing)     AS stage_listing,
        SUM(reached_detail)      AS stage_detail,
        SUM(reached_cart)        AS stage_cart,
        SUM(reached_shipping)    AS stage_shipping,
        SUM(reached_billing)     AS stage_billing,
        SUM(reached_confirmation) AS stage_confirmation
    FROM session_stage
)
SELECT '1. Landing'             AS stage, stage_landing      AS sessions,
       ROUND(100.0 * stage_landing / tracked_sessions, 2) AS pct_of_tracked FROM funnel
UNION ALL SELECT '2. Product listing', stage_listing,
       ROUND(100.0 * stage_listing / tracked_sessions, 2) FROM funnel
UNION ALL SELECT '3. Product detail', stage_detail,
       ROUND(100.0 * stage_detail / tracked_sessions, 2) FROM funnel
UNION ALL SELECT '4. Cart', stage_cart,
       ROUND(100.0 * stage_cart / tracked_sessions, 2) FROM funnel
UNION ALL SELECT '5. Shipping', stage_shipping,
       ROUND(100.0 * stage_shipping / tracked_sessions, 2) FROM funnel
UNION ALL SELECT '6. Billing', stage_billing,
       ROUND(100.0 * stage_billing / tracked_sessions, 2) FROM funnel
UNION ALL SELECT '7. Order confirmation', stage_confirmation,
       ROUND(100.0 * stage_confirmation / tracked_sessions, 2) FROM funnel;

-- Step-to-step conversion, which localises the leak
WITH session_stage AS (
    SELECT
        s.website_session_id,
        MAX(CASE WHEN p.pageview_url IN ('/home','/lander-1','/lander-2','/lander-3','/lander-4','/lander-5') THEN 1 ELSE 0 END) AS reached_landing,
        MAX(CASE WHEN p.pageview_url = '/products' THEN 1 ELSE 0 END) AS reached_listing,
        MAX(CASE WHEN p.pageview_url IN ('/the-original-mr-fuzzy','/the-forever-love-bear',
                                         '/the-birthday-sugar-panda','/the-hudson-river-mini-bear') THEN 1 ELSE 0 END) AS reached_detail,
        MAX(CASE WHEN p.pageview_url = '/cart' THEN 1 ELSE 0 END) AS reached_cart,
        MAX(CASE WHEN p.pageview_url = '/thank-you-for-your-order' THEN 1 ELSE 0 END) AS reached_confirmation
    FROM website_sessions s
    JOIN website_pageviews p USING (website_session_id)
    GROUP BY s.website_session_id
)
SELECT
    COUNT(*)                                                                   AS tracked_sessions,
    ROUND(100.0 * SUM(reached_listing) / COUNT(*), 2)                          AS pct_reaching_listing,
    ROUND(100.0 * SUM(reached_detail)  / NULLIF(SUM(reached_listing), 0), 2)   AS listing_to_detail_pct,
    ROUND(100.0 * SUM(reached_cart)    / NULLIF(SUM(reached_detail), 0), 2)    AS detail_to_cart_pct,
    ROUND(100.0 * SUM(reached_confirmation) / NULLIF(SUM(reached_cart), 0), 2) AS cart_to_order_pct,
    ROUND(100.0 * SUM(reached_confirmation) / COUNT(*), 2)                     AS end_to_end_pct
FROM session_stage;

-- ---------------------------------------------------------------------------
-- A3. Channel scorecard — traffic quality, not just traffic volume
-- ---------------------------------------------------------------------------
WITH session_orders AS (
    SELECT
        s.website_session_id,
        COALESCE(s.utm_source, 'direct') AS traffic_source,
        MAX(CASE WHEN o.order_id IS NOT NULL THEN 1 ELSE 0 END) AS converted
    FROM website_sessions s
    LEFT JOIN orders o USING (website_session_id)
    GROUP BY s.website_session_id, traffic_source
)
SELECT
    traffic_source,
    COUNT(*)                                                        AS sessions,
    SUM(converted)                                                  AS orders,
    ROUND(100.0 * SUM(converted) / COUNT(*), 2)                     AS conversion_rate_pct,
    ROUND(SUM(converted)::numeric / NULLIF(COUNT(*), 0), 4)         AS orders_per_session,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2)              AS pct_of_sessions
FROM session_orders
GROUP BY traffic_source
ORDER BY conversion_rate_pct DESC;

-- Channel revenue and revenue per session
SELECT
    COALESCE(s.utm_source, 'direct')                  AS traffic_source,
    COUNT(DISTINCT s.website_session_id)              AS sessions,
    COUNT(DISTINCT o.order_id)                        AS orders,
    ROUND(SUM(o.price_usd), 2)                        AS revenue_usd,
    ROUND(SUM(o.price_usd) / COUNT(DISTINCT s.website_session_id), 2) AS revenue_per_session_usd,
    ROUND(AVG(o.price_usd), 2)                        AS aov_usd
FROM website_sessions s
LEFT JOIN orders o USING (website_session_id)
GROUP BY traffic_source
ORDER BY revenue_usd DESC;

-- ---------------------------------------------------------------------------
-- A4. Device performance — traffic share vs revenue share
-- ---------------------------------------------------------------------------
SELECT
    s.device_type,
    COUNT(DISTINCT s.website_session_id)              AS sessions,
    COUNT(DISTINCT o.order_id)                        AS orders,
    ROUND(100.0 * COUNT(DISTINCT o.order_id)
              / COUNT(DISTINCT s.website_session_id), 2) AS conversion_rate_pct,
    ROUND(SUM(o.price_usd), 2)                        AS revenue_usd,
    ROUND(AVG(o.price_usd), 2)                        AS aov_usd,
    ROUND(SUM(o.price_usd) / COUNT(DISTINCT s.website_session_id), 2) AS revenue_per_session_usd
FROM website_sessions s
LEFT JOIN orders o USING (website_session_id)
GROUP BY s.device_type
ORDER BY revenue_usd DESC;

-- Device x source matrix, to isolate the real problem cell
SELECT
    s.device_type,
    COALESCE(s.utm_source, 'direct')  AS traffic_source,
    COUNT(DISTINCT s.website_session_id) AS sessions,
    COUNT(DISTINCT o.order_id)           AS orders,
    ROUND(100.0 * COUNT(DISTINCT o.order_id)
              / COUNT(DISTINCT s.website_session_id), 2) AS conversion_rate_pct
FROM website_sessions s
LEFT JOIN orders o USING (website_session_id)
GROUP BY s.device_type, traffic_source
ORDER BY sessions DESC;

-- ---------------------------------------------------------------------------
-- A5. New vs returning visitors — is the repeat base under-monetised?
-- ---------------------------------------------------------------------------
SELECT
    CASE WHEN s.is_repeat_session = 1 THEN 'Returning' ELSE 'New' END AS visitor_type,
    COUNT(DISTINCT s.website_session_id)              AS sessions,
    COUNT(DISTINCT s.user_id)                         AS users,
    COUNT(DISTINCT o.order_id)                        AS orders,
    ROUND(100.0 * COUNT(DISTINCT o.order_id)
              / COUNT(DISTINCT s.website_session_id), 2) AS conversion_rate_pct,
    ROUND(AVG(o.price_usd), 2)                        AS aov_usd,
    ROUND(SUM(o.price_usd), 2)                        AS revenue_usd
FROM website_sessions s
LEFT JOIN orders o USING (website_session_id)
GROUP BY visitor_type;

-- ---------------------------------------------------------------------------
-- A6. Refund concentration — which products create refund cost
-- ---------------------------------------------------------------------------
SELECT
    p.product_name,
    COUNT(DISTINCT i.order_item_id)                                   AS units_sold,
    COUNT(r.order_item_refund_id)                                     AS units_refunded,
    ROUND(100.0 * COUNT(r.order_item_refund_id)
              / COUNT(DISTINCT i.order_item_id), 2)                   AS refund_rate_pct,
    ROUND(SUM(i.price_usd), 2)                                        AS revenue_usd,
    ROUND(COALESCE(SUM(r.refund_amount_usd), 0), 2)                   AS refund_usd,
    ROUND(100.0 * COALESCE(SUM(r.refund_amount_usd), 0) / SUM(i.price_usd), 2) AS refund_value_pct
FROM order_items i
JOIN products p USING (product_id)
LEFT JOIN order_item_refunds r USING (order_item_id)
GROUP BY p.product_name
ORDER BY refund_usd DESC;

-- Refund lag: how long after purchase does the refund occur?
SELECT
    ROUND(AVG(r.created_at::date - o.created_at::date), 1) AS avg_days_to_refund,
    MIN(r.created_at::date - o.created_at::date)           AS min_days,
    MAX(r.created_at::date - o.created_at::date)           AS max_days
FROM order_item_refunds r
JOIN orders o USING (order_id);

-- ---------------------------------------------------------------------------
-- A7. Basket composition — cross-sell pairs
-- ---------------------------------------------------------------------------
SELECT
    p1.product_name AS product_a,
    p2.product_name AS product_b,
    COUNT(*)        AS times_bought_together
FROM order_items a
JOIN order_items b
      ON a.order_id = b.order_id
     AND a.product_id < b.product_id
JOIN products p1 ON p1.product_id = a.product_id
JOIN products p2 ON p2.product_id = b.product_id
GROUP BY product_a, product_b
ORDER BY times_bought_together DESC
LIMIT 10;

-- Basket size distribution
SELECT
    items_purchased,
    COUNT(*)                     AS orders,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM orders), 2) AS pct_of_orders,
    ROUND(AVG(price_usd), 2)     AS aov_usd
FROM orders
GROUP BY items_purchased
ORDER BY items_purchased;

-- ---------------------------------------------------------------------------
-- A8. Landing page performance — where paid traffic actually lands
-- ---------------------------------------------------------------------------
WITH first_page AS (
    SELECT
        p.website_session_id,
        p.pageview_url,
        ROW_NUMBER() OVER (PARTITION BY p.website_session_id
                           ORDER BY p.website_pageview_id) AS rn
    FROM website_pageviews p
)
SELECT
    f.pageview_url                                   AS landing_page,
    COUNT(DISTINCT f.website_session_id)             AS sessions,
    COUNT(DISTINCT o.order_id)                       AS orders,
    ROUND(100.0 * COUNT(DISTINCT o.order_id)
              / COUNT(DISTINCT f.website_session_id), 2) AS conversion_rate_pct,
    ROUND(SUM(o.price_usd), 2)                       AS revenue_usd
FROM first_page f
LEFT JOIN orders o USING (website_session_id)
WHERE f.rn = 1
GROUP BY f.pageview_url
ORDER BY sessions DESC
LIMIT 15;

-- ---------------------------------------------------------------------------
-- A9. Product launch cohorts
-- ---------------------------------------------------------------------------
SELECT
    p.product_id,
    p.product_name,
    to_char(p.created_at, 'YYYY-MM')                  AS launch_month,
    COUNT(DISTINCT i.order_id)                        AS orders,
    ROUND(SUM(i.price_usd), 2)                        AS revenue_usd,
    ROUND(AVG(i.price_usd), 2)                        AS avg_selling_price_usd,
    ROUND(100.0 * COALESCE(SUM(r.refund_amount_usd), 0)
              / NULLIF(SUM(i.price_usd), 0), 2)       AS refund_rate_pct
FROM products p
LEFT JOIN order_items i USING (product_id)
LEFT JOIN order_item_refunds r USING (order_item_id)
GROUP BY p.product_id, p.product_name, launch_month
ORDER BY revenue_usd DESC;

-- ---------------------------------------------------------------------------
-- A10. Net revenue bridge — gross, refunds, net, by month
-- ---------------------------------------------------------------------------
WITH gross AS (
    SELECT to_char(created_at, 'YYYY-MM') AS month, SUM(price_usd) AS gross_usd
    FROM orders GROUP BY month
),
ref AS (
    SELECT to_char(created_at, 'YYYY-MM') AS month, SUM(refund_amount_usd) AS refund_usd
    FROM order_item_refunds GROUP BY month
)
SELECT
    g.month,
    ROUND(g.gross_usd, 2)                          AS gross_revenue_usd,
    ROUND(COALESCE(r.refund_usd, 0), 2)            AS refund_usd,
    ROUND(g.gross_usd - COALESCE(r.refund_usd, 0), 2) AS net_revenue_usd,
    ROUND(100.0 * COALESCE(r.refund_usd, 0) / g.gross_usd, 2) AS refund_rate_pct
FROM gross g
LEFT JOIN ref r USING (month)
ORDER BY g.month;
