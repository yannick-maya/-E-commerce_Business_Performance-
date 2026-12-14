-- ============================================================================
-- 01_schema_ddl.sql
-- E-commerce Business Performance & Customer Behaviour Analysis
-- Maven Fuzzy Factory — raw layer schema (MySQL 8+)
--
-- Purpose: materialise the six source extracts as typed, keyed tables before
-- any analysis. Keeping the raw grain intact guarantees every downstream KPI
-- can be traced back to a single row of source data.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS maven_fuzzy_factory
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_0900_ai_ci;

USE maven_fuzzy_factory;

DROP TABLE IF EXISTS order_item_refunds;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS website_pageviews;
DROP TABLE IF EXISTS website_sessions;
DROP TABLE IF EXISTS products;

-- ---------------------------------------------------------------------------
-- Dimension: products
-- ---------------------------------------------------------------------------
CREATE TABLE products (
    product_id    INT           NOT NULL,
    created_at    DATETIME      NOT NULL,
    product_name  VARCHAR(100)  NOT NULL,
    PRIMARY KEY (product_id)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------------
-- Traffic spine: website_sessions
-- ---------------------------------------------------------------------------
CREATE TABLE website_sessions (
    website_session_id INT          NOT NULL,
    created_at         DATETIME     NOT NULL,
    user_id            INT          NOT NULL,
    is_repeat_session  TINYINT      NOT NULL DEFAULT 0,
    utm_source         VARCHAR(50)  NULL,
    utm_campaign       VARCHAR(50)  NULL,
    utm_content        VARCHAR(50)  NULL,
    device_type        VARCHAR(20)  NOT NULL,
    http_referer       VARCHAR(255) NULL,
    PRIMARY KEY (website_session_id),
    KEY idx_sessions_created (created_at),
    KEY idx_sessions_user (user_id),
    KEY idx_sessions_source (utm_source)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------------
-- Behaviour: website_pageviews
-- ---------------------------------------------------------------------------
CREATE TABLE website_pageviews (
    website_pageview_id INT          NOT NULL,
    created_at          DATETIME     NOT NULL,
    website_session_id  INT          NOT NULL,
    pageview_url        VARCHAR(255) NOT NULL,
    PRIMARY KEY (website_pageview_id),
    KEY idx_pageviews_session (website_session_id),
    KEY idx_pageviews_created (created_at),
    CONSTRAINT fk_pageviews_session
        FOREIGN KEY (website_session_id) REFERENCES website_sessions (website_session_id)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------------
-- Fact: orders
-- ---------------------------------------------------------------------------
CREATE TABLE orders (
    order_id            INT           NOT NULL,
    created_at          DATETIME      NOT NULL,
    website_session_id  INT           NOT NULL,
    user_id             INT           NOT NULL,
    primary_product_id  INT           NOT NULL,
    items_purchased     INT           NOT NULL,
    price_usd           DECIMAL(10,2) NOT NULL,
    cogs_usd            DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (order_id),
    KEY idx_orders_created (created_at),
    KEY idx_orders_session (website_session_id),
    KEY idx_orders_product (primary_product_id),
    CONSTRAINT fk_orders_session
        FOREIGN KEY (website_session_id) REFERENCES website_sessions (website_session_id),
    CONSTRAINT fk_orders_product
        FOREIGN KEY (primary_product_id) REFERENCES products (product_id)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------------
-- Fact: order_items (basket composition)
-- ---------------------------------------------------------------------------
CREATE TABLE order_items (
    order_item_id    INT           NOT NULL,
    created_at       DATETIME      NOT NULL,
    order_id         INT           NOT NULL,
    product_id       INT           NOT NULL,
    is_primary_item  TINYINT       NOT NULL DEFAULT 0,
    price_usd        DECIMAL(10,2) NOT NULL,
    cogs_usd         DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (order_item_id),
    KEY idx_items_order (order_id),
    KEY idx_items_product (product_id),
    CONSTRAINT fk_items_order
        FOREIGN KEY (order_id) REFERENCES orders (order_id),
    CONSTRAINT fk_items_product
        FOREIGN KEY (product_id) REFERENCES products (product_id)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------------
-- Fact: order_item_refunds
-- ---------------------------------------------------------------------------
CREATE TABLE order_item_refunds (
    order_item_refund_id INT           NOT NULL,
    created_at           DATETIME      NOT NULL,
    order_item_id        INT           NOT NULL,
    order_id             INT           NOT NULL,
    refund_amount_usd    DECIMAL(10,2) NOT NULL,
    PRIMARY KEY (order_item_refund_id),
    KEY idx_refunds_order_item (order_item_id),
    KEY idx_refunds_order (order_id),
    KEY idx_refunds_created (created_at),
    CONSTRAINT fk_refunds_order_item
        FOREIGN KEY (order_item_id) REFERENCES order_items (order_item_id),
    CONSTRAINT fk_refunds_order
        FOREIGN KEY (order_id) REFERENCES orders (order_id)
) ENGINE = InnoDB;

-- ---------------------------------------------------------------------------
-- Load helper — adjust the absolute paths to your local data/raw folder.
-- Requires the server to run with --local-infile=1.
-- ---------------------------------------------------------------------------
-- LOAD DATA LOCAL INFILE 'C:/data/raw/products.csv'
--   INTO TABLE products        FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 ROWS;
-- LOAD DATA LOCAL INFILE 'C:/data/raw/website_sessions.csv'
--   INTO TABLE website_sessions FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 ROWS;
-- LOAD DATA LOCAL INFILE 'C:/data/raw/website_pageviews.csv'
--   INTO TABLE website_pageviews FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 ROWS;
-- LOAD DATA LOCAL INFILE 'C:/data/raw/orders_mav.csv'
--   INTO TABLE orders         FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 ROWS;
-- LOAD DATA LOCAL INFILE 'C:/data/raw/order_items.csv'
--   INTO TABLE order_items    FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 ROWS;
-- LOAD DATA LOCAL INFILE 'C:/data/raw/order_item_refunds.csv'
--   INTO TABLE order_item_refunds FIELDS TERMINATED BY ',' ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 ROWS;

-- ---------------------------------------------------------------------------
-- C11 — normalise sentinel values. The source extract encodes missing UTM
-- fields with the literal text 'NULL', not an empty field. Run after load:
--
--   UPDATE website_sessions
--      SET utm_source   = NULLIF(utm_source,   'NULL'),
--          utm_campaign = NULLIF(utm_campaign, 'NULL'),
--          utm_content  = NULLIF(utm_content,  'NULL'),
--          http_referer = NULLIF(http_referer, 'NULL');
-- ---------------------------------------------------------------------------

-- ---------------------------------------------------------------------------
-- Post-load integrity checks (expected: zero rows returned for orphans)
-- ---------------------------------------------------------------------------
-- SELECT COUNT(*) FROM website_pageviews p
--   LEFT JOIN website_sessions s USING (website_session_id)
--  WHERE s.website_session_id IS NULL;

-- SELECT COUNT(*) FROM orders o
--   LEFT JOIN website_sessions s USING (website_session_id)
--  WHERE s.website_session_id IS NULL;

-- SELECT COUNT(*) FROM order_items i
--   LEFT JOIN orders o USING (order_id)
--  WHERE o.order_id IS NULL;

-- SELECT COUNT(*) FROM order_item_refunds r
--   LEFT JOIN order_items i USING (order_item_id)
--  WHERE i.order_item_id IS NULL;
