-- ============================================================================
-- 01_schema_ddl.sql  —  PostgreSQL 13+ port
-- E-commerce Business Performance & Customer Behaviour Analysis
-- Maven Fuzzy Factory — raw layer schema
--
-- Validated on PostgreSQL 18.4 (see reports/exports/sql_validation.md).
-- The MySQL version of the same schema is in sql/01_schema_ddl.sql.
--
-- Run inside the `maven_fuzzy_factory` database:
--     psql -U postgres -d maven_fuzzy_factory -f sql/postgres/01_schema_ddl.sql
-- ============================================================================

DROP TABLE IF EXISTS order_item_refunds CASCADE;
DROP TABLE IF EXISTS order_items        CASCADE;
DROP TABLE IF EXISTS orders             CASCADE;
DROP TABLE IF EXISTS website_pageviews  CASCADE;
DROP TABLE IF EXISTS website_sessions   CASCADE;
DROP TABLE IF EXISTS products           CASCADE;

-- ---------------------------------------------------------------------------
-- Dimension: products
-- ---------------------------------------------------------------------------
CREATE TABLE products (
    product_id    INTEGER       NOT NULL,
    created_at    TIMESTAMP     NOT NULL,
    product_name  VARCHAR(100)  NOT NULL,
    PRIMARY KEY (product_id)
);

-- ---------------------------------------------------------------------------
-- Traffic spine: website_sessions
-- ---------------------------------------------------------------------------
CREATE TABLE website_sessions (
    website_session_id INTEGER      NOT NULL,
    created_at         TIMESTAMP    NOT NULL,
    user_id            INTEGER      NOT NULL,
    is_repeat_session  SMALLINT     NOT NULL DEFAULT 0,
    utm_source         VARCHAR(50)  NULL,
    utm_campaign       VARCHAR(50)  NULL,
    utm_content        VARCHAR(50)  NULL,
    device_type        VARCHAR(20)  NOT NULL,
    http_referer       VARCHAR(512) NULL,
    PRIMARY KEY (website_session_id)
);

CREATE INDEX idx_sessions_created ON website_sessions (created_at);
CREATE INDEX idx_sessions_user    ON website_sessions (user_id);
CREATE INDEX idx_sessions_source  ON website_sessions (utm_source);

-- ---------------------------------------------------------------------------
-- Behaviour: website_pageviews
-- ---------------------------------------------------------------------------
CREATE TABLE website_pageviews (
    website_pageview_id INTEGER       NOT NULL,
    created_at          TIMESTAMP     NOT NULL,
    website_session_id  INTEGER       NOT NULL,
    pageview_url        VARCHAR(255)  NOT NULL,
    PRIMARY KEY (website_pageview_id),
    CONSTRAINT fk_pageviews_session
        FOREIGN KEY (website_session_id) REFERENCES website_sessions (website_session_id)
);

CREATE INDEX idx_pageviews_session ON website_pageviews (website_session_id);
CREATE INDEX idx_pageviews_created ON website_pageviews (created_at);

-- ---------------------------------------------------------------------------
-- Fact: orders
-- ---------------------------------------------------------------------------
CREATE TABLE orders (
    order_id            INTEGER        NOT NULL,
    created_at          TIMESTAMP      NOT NULL,
    website_session_id  INTEGER        NOT NULL,
    user_id             INTEGER        NOT NULL,
    primary_product_id  INTEGER        NOT NULL,
    items_purchased     INTEGER        NOT NULL,
    price_usd           NUMERIC(10,2)  NOT NULL,
    cogs_usd            NUMERIC(10,2)  NOT NULL,
    PRIMARY KEY (order_id),
    CONSTRAINT fk_orders_session
        FOREIGN KEY (website_session_id) REFERENCES website_sessions (website_session_id),
    CONSTRAINT fk_orders_product
        FOREIGN KEY (primary_product_id) REFERENCES products (product_id)
);

CREATE INDEX idx_orders_created ON orders (created_at);
CREATE INDEX idx_orders_session ON orders (website_session_id);
CREATE INDEX idx_orders_product ON orders (primary_product_id);

-- ---------------------------------------------------------------------------
-- Fact: order_items (basket composition)
-- ---------------------------------------------------------------------------
CREATE TABLE order_items (
    order_item_id    INTEGER        NOT NULL,
    created_at       TIMESTAMP      NOT NULL,
    order_id         INTEGER        NOT NULL,
    product_id       INTEGER        NOT NULL,
    is_primary_item  SMALLINT       NOT NULL DEFAULT 0,
    price_usd        NUMERIC(10,2)  NOT NULL,
    cogs_usd         NUMERIC(10,2)  NOT NULL,
    PRIMARY KEY (order_item_id),
    CONSTRAINT fk_items_order
        FOREIGN KEY (order_id) REFERENCES orders (order_id),
    CONSTRAINT fk_items_product
        FOREIGN KEY (product_id) REFERENCES products (product_id)
);

CREATE INDEX idx_items_order   ON order_items (order_id);
CREATE INDEX idx_items_product ON order_items (product_id);

-- ---------------------------------------------------------------------------
-- Fact: order_item_refunds
-- ---------------------------------------------------------------------------
CREATE TABLE order_item_refunds (
    order_item_refund_id INTEGER        NOT NULL,
    created_at           TIMESTAMP      NOT NULL,
    order_item_id        INTEGER        NOT NULL,
    order_id             INTEGER        NOT NULL,
    refund_amount_usd    NUMERIC(10,2)  NOT NULL,
    PRIMARY KEY (order_item_refund_id),
    CONSTRAINT fk_refunds_order_item
        FOREIGN KEY (order_item_id) REFERENCES order_items (order_item_id),
    CONSTRAINT fk_refunds_order
        FOREIGN KEY (order_id) REFERENCES orders (order_id)
);

CREATE INDEX idx_refunds_order_item ON order_item_refunds (order_item_id);
CREATE INDEX idx_refunds_order      ON order_item_refunds (order_id);
CREATE INDEX idx_refunds_created    ON order_item_refunds (created_at);

-- ---------------------------------------------------------------------------
-- Load (client side, no server configuration needed):
--
--   \copy products            FROM 'data/raw/products.csv'            CSV HEADER
--   \copy website_sessions    FROM 'data/raw/website_sessions.csv'    CSV HEADER
--   \copy website_pageviews   FROM 'data/raw/website_pageviews.csv'   CSV HEADER
--   \copy orders              FROM 'data/raw/orders_mav.csv'          CSV HEADER
--   \copy order_items         FROM 'data/raw/order_items.csv'         CSV HEADER
--   \copy order_item_refunds  FROM 'data/raw/order_item_refunds.csv'  CSV HEADER
--
-- Use scripts/04_load_postgres.py to run the whole load and the validation
-- in one command.
-- ---------------------------------------------------------------------------

-- ---------------------------------------------------------------------------
-- C11 — normalise sentinel values. The source extract encodes missing UTM
-- fields with the literal text 'NULL', not an empty field:
--   utm_source / utm_campaign / utm_content = 'NULL' on 83,328 sessions
--   http_referer = 'NULL' on 39,917 sessions
-- Left untreated, 'NULL' becomes a traffic source and inflates the channel
-- table. Run sql/postgres/01b_normalise.sql after the load.
-- ---------------------------------------------------------------------------

-- ---------------------------------------------------------------------------
-- Post-load integrity checks (expected: zero rows returned for orphans)
-- ---------------------------------------------------------------------------
-- SELECT COUNT(*) FROM website_pageviews p
--   LEFT JOIN website_sessions s USING (website_session_id)
--  WHERE s.website_session_id IS NULL;
--
-- SELECT COUNT(*) FROM orders o
--   LEFT JOIN website_sessions s USING (website_session_id)
--  WHERE s.website_session_id IS NULL;
--
-- SELECT COUNT(*) FROM order_items i
--   LEFT JOIN orders o USING (order_id)
--  WHERE o.order_id IS NULL;
--
-- SELECT COUNT(*) FROM order_item_refunds r
--   LEFT JOIN order_items i USING (order_item_id)
--  WHERE i.order_item_id IS NULL;
