-- ============================================================================
-- 04_reporting_views.sql
-- Presentation layer consumed by Power BI and Excel.
--
-- Design rule: Power BI imports FLAT, pre-aggregated, grain-stable views.
-- All metric logic lives here (single source of truth); DAX in the report is
-- used only for ratios, time intelligence and slicer interaction.
-- ============================================================================

USE maven_fuzzy_factory;

-- ---------------------------------------------------------------------------
-- Calendar dimension
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW dim_calendar AS
WITH RECURSIVE d AS (
    SELECT DATE(MIN(created_at)) AS dt FROM orders
    UNION ALL
    SELECT dt + INTERVAL 1 DAY FROM d
    WHERE dt < (SELECT DATE(MAX(created_at)) FROM orders)
)
SELECT
    dt                                              AS date_key,
    YEAR(dt)                                        AS year,
    QUARTER(dt)                                     AS quarter,
    DATE_FORMAT(dt, '%Y-%m')                        AS year_month,
    MONTH(dt)                                       AS month_number,
    MONTHNAME(dt)                                   AS month_name,
    WEEK(dt, 3)                                     AS iso_week,
    DAYNAME(dt)                                     AS day_name,
    CASE WHEN DAYOFWEEK(dt) IN (1, 7) THEN 1 ELSE 0 END AS is_weekend
FROM d;

-- ---------------------------------------------------------------------------
-- Order-level fact: one row per order, refunds rolled up
-- Never join order_items here — it would fan out and double-count revenue.
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_orders AS
WITH refunds AS (
    SELECT
        r.order_id,
        COUNT(*)                                 AS refund_events,
        SUM(r.refund_amount_usd)                 AS refund_usd
    FROM order_item_refunds r
    GROUP BY r.order_id
)
SELECT
    o.order_id,
    o.created_at,
    DATE(o.created_at)                  AS order_date,
    DATE_FORMAT(o.created_at, '%Y-%m')  AS year_month,
    o.website_session_id,
    o.user_id,
    o.primary_product_id,
    p.product_name                      AS primary_product_name,
    s.device_type,
    COALESCE(s.utm_source, 'direct')    AS traffic_source,
    s.utm_campaign,
    s.is_repeat_session,
    o.items_purchased,
    o.price_usd                         AS gross_revenue_usd,
    o.cogs_usd,
    o.price_usd - o.cogs_usd            AS gross_profit_usd,
    COALESCE(rf.refund_events, 0)       AS refund_events,
    COALESCE(rf.refund_usd, 0)          AS refund_usd,
    o.price_usd - COALESCE(rf.refund_usd, 0) AS net_revenue_usd
FROM orders o
JOIN products p              ON p.product_id = o.primary_product_id
JOIN website_sessions s      ON s.website_session_id = o.website_session_id
LEFT JOIN refunds rf         ON rf.order_id = o.order_id;

-- ---------------------------------------------------------------------------
-- Session-level fact: every session, conversion flag, pageview depth
-- Denominator table for all conversion metrics.
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_sessions AS
WITH pv AS (
    SELECT
        website_session_id,
        COUNT(*)             AS pageviews,
        MIN(created_at)      AS first_pageview_at,
        MAX(created_at)      AS last_pageview_at
    FROM website_pageviews
    GROUP BY website_session_id
),
ord AS (
    SELECT
        website_session_id,
        COUNT(DISTINCT order_id) AS orders,
        SUM(price_usd)           AS session_revenue_usd
    FROM orders
    GROUP BY website_session_id
)
SELECT
    s.website_session_id,
    s.created_at,
    DATE(s.created_at)                        AS session_date,
    DATE_FORMAT(s.created_at, '%Y-%m')        AS year_month,
    s.user_id,
    s.is_repeat_session,
    CASE WHEN s.is_repeat_session = 1 THEN 'Returning' ELSE 'New' END AS visitor_type,
    COALESCE(s.utm_source, 'direct')          AS traffic_source,
    s.utm_campaign,
    s.utm_content,
    s.device_type,
    COALESCE(pv.pageviews, 0)                 AS pageviews,
    COALESCE(ord.orders, 0)                   AS orders,
    CASE WHEN COALESCE(ord.orders, 0) > 0 THEN 1 ELSE 0 END AS converted,
    COALESCE(ord.session_revenue_usd, 0)      AS session_revenue_usd
FROM website_sessions s
LEFT JOIN pv  ON pv.website_session_id = s.website_session_id
LEFT JOIN ord ON ord.website_session_id = s.website_session_id;

-- ---------------------------------------------------------------------------
-- Line-item fact with product and refund attribution
-- Source of truth for product revenue and refund rate.
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_order_items AS
SELECT
    i.order_item_id,
    i.order_id,
    i.created_at,
    DATE_FORMAT(i.created_at, '%Y-%m')       AS year_month,
    i.product_id,
    p.product_name,
    CASE
        WHEN i.price_usd <  50 THEN 'Entry (< $50)'
        WHEN i.price_usd < 100 THEN 'Core ($50–$99)'
        ELSE                        'Premium ($100+)'
    END                                      AS price_band,
    i.is_primary_item,
    i.price_usd                              AS revenue_usd,
    i.cogs_usd,
    i.price_usd - i.cogs_usd                 AS gross_profit_usd,
    CASE WHEN r.order_item_refund_id IS NULL THEN 0 ELSE 1 END AS is_refunded,
    COALESCE(r.refund_amount_usd, 0)         AS refund_usd
FROM order_items i
JOIN products p                     ON p.product_id = i.product_id
LEFT JOIN order_item_refunds r      ON r.order_item_id = i.order_item_id;

-- ---------------------------------------------------------------------------
-- Pre-aggregated KPI views for the dashboard (small, fast refresh)
-- ---------------------------------------------------------------------------
CREATE OR REPLACE VIEW vw_monthly_kpis AS
SELECT
    o.year_month,
    COUNT(DISTINCT o.order_id)                    AS orders,
    COUNT(DISTINCT o.website_session_id)          AS converting_sessions,
    ROUND(SUM(o.gross_revenue_usd), 2)            AS gross_revenue_usd,
    ROUND(SUM(o.refund_usd), 2)                   AS refund_usd,
    ROUND(SUM(o.net_revenue_usd), 2)              AS net_revenue_usd,
    ROUND(AVG(o.gross_revenue_usd), 2)            AS aov_usd,
    ROUND(SUM(o.gross_profit_usd), 2)             AS gross_profit_usd,
    ROUND(100 * SUM(o.refund_usd) / SUM(o.gross_revenue_usd), 2) AS refund_rate_pct
FROM vw_orders o
GROUP BY o.year_month;

CREATE OR REPLACE VIEW vw_channel_performance AS
SELECT
    traffic_source,
    COUNT(*)                                   AS sessions,
    SUM(converted)                             AS orders,
    ROUND(100 * SUM(converted) / COUNT(*), 2)  AS conversion_rate_pct,
    ROUND(SUM(session_revenue_usd), 2)         AS revenue_usd,
    ROUND(SUM(session_revenue_usd) / COUNT(*), 2) AS revenue_per_session_usd,
    ROUND(AVG(CASE WHEN converted = 1 THEN session_revenue_usd END), 2) AS aov_usd
FROM vw_sessions
GROUP BY traffic_source;

CREATE OR REPLACE VIEW vw_device_performance AS
SELECT
    device_type,
    COUNT(*)                                   AS sessions,
    SUM(converted)                             AS orders,
    ROUND(100 * SUM(converted) / COUNT(*), 2)  AS conversion_rate_pct,
    ROUND(SUM(session_revenue_usd), 2)         AS revenue_usd,
    ROUND(SUM(session_revenue_usd) / COUNT(*), 2) AS revenue_per_session_usd
FROM vw_sessions
GROUP BY device_type;

CREATE OR REPLACE VIEW vw_product_performance AS
SELECT
    product_id,
    product_name,
    price_band,
    COUNT(DISTINCT order_id)                   AS orders,
    COUNT(*)                                   AS units_sold,
    ROUND(SUM(revenue_usd), 2)                 AS revenue_usd,
    ROUND(SUM(refund_usd), 2)                  AS refund_usd,
    ROUND(SUM(revenue_usd) - SUM(refund_usd), 2) AS net_revenue_usd,
    ROUND(100 * SUM(refund_usd) / NULLIF(SUM(revenue_usd), 0), 2) AS refund_rate_pct,
    ROUND(100 * SUM(revenue_usd)
              / (SELECT SUM(revenue_usd) FROM vw_order_items), 2) AS pct_of_revenue
FROM vw_order_items
GROUP BY product_id, product_name, price_band;

CREATE OR REPLACE VIEW vw_kpi_summary AS
SELECT
    (SELECT COUNT(*) FROM vw_orders)                     AS total_orders,
    (SELECT ROUND(SUM(gross_revenue_usd), 2) FROM vw_orders)   AS total_revenue_usd,
    (SELECT ROUND(SUM(refund_usd), 2) FROM vw_orders)          AS total_refunds_usd,
    (SELECT ROUND(SUM(net_revenue_usd), 2) FROM vw_orders)     AS net_revenue_usd,
    (SELECT ROUND(AVG(gross_revenue_usd), 2) FROM vw_orders)   AS avg_order_value_usd,
    (SELECT COUNT(*) FROM vw_sessions)                   AS total_sessions,
    (SELECT ROUND(100.0 * (SELECT COUNT(*) FROM vw_orders)
                        / NULLIF((SELECT COUNT(*) FROM vw_sessions), 0), 2)) AS conversion_rate_pct;
