-- Core transactional tables. ADD COLUMN IF NOT EXISTS keeps this script
-- safe to run against the existing project database.
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY,
    customer_name VARCHAR(100) NOT NULL
);
ALTER TABLE customers ADD COLUMN IF NOT EXISTS customer_address VARCHAR(255);

CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY,
    product_name VARCHAR(150) NOT NULL,
    brand VARCHAR(100) NOT NULL,
    product_type VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS product_variants (
    variant_id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    variant_name VARCHAR(50) NOT NULL,
    quantity_grams INTEGER NOT NULL CHECK (quantity_grams > 0),
    unit_selling_price NUMERIC(12, 2) NOT NULL CHECK (unit_selling_price >= 0),
    unit_product_cost NUMERIC(12, 2) NOT NULL CHECK (unit_product_cost >= 0),
    UNIQUE (product_id, variant_name)
);

CREATE TABLE IF NOT EXISTS delivery_agents (
    delivery_id INTEGER PRIMARY KEY,
    delivery_name VARCHAR(100) NOT NULL
);

CREATE TABLE IF NOT EXISTS app_users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    full_name VARCHAR(100) NOT NULL,
    password_hash TEXT NOT NULL,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    role VARCHAR(20) NOT NULL DEFAULT 'customer',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Admin accounts are app users too, but they do not own customer orders.
ALTER TABLE app_users ALTER COLUMN customer_id DROP NOT NULL;

CREATE TABLE IF NOT EXISTS price_history (
    price_id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    variant_id INTEGER NOT NULL REFERENCES product_variants(variant_id),
    unit_selling_price NUMERIC(12, 2) NOT NULL CHECK (unit_selling_price >= 0),
    effective_from TIMESTAMP NOT NULL,
    effective_to TIMESTAMP,
    CHECK (effective_to IS NULL OR effective_to >= effective_from)
);

CREATE TABLE IF NOT EXISTS orders (
    order_id INTEGER PRIMARY KEY,
    order_datetime TIMESTAMP NOT NULL,
    customer_id INTEGER NOT NULL REFERENCES customers(customer_id),
    delivery_area VARCHAR(100)
);
ALTER TABLE orders ADD COLUMN IF NOT EXISTS delivery_id INTEGER
    REFERENCES delivery_agents(delivery_id);
ALTER TABLE orders ADD COLUMN IF NOT EXISTS order_status VARCHAR(20) NOT NULL
    DEFAULT 'delivered';
ALTER TABLE orders ADD COLUMN IF NOT EXISTS order_source VARCHAR(20) NOT NULL
    DEFAULT 'etl';

CREATE TABLE IF NOT EXISTS order_items (
    order_item_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(order_id),
    product_id INTEGER NOT NULL REFERENCES products(product_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_selling_price NUMERIC(12, 2) NOT NULL CHECK (unit_selling_price >= 0),
    discount_amount NUMERIC(12, 2) NOT NULL DEFAULT 0
        CHECK (discount_amount >= 0),
    refund_amount NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (refund_amount >= 0),
    unit_product_cost NUMERIC(12, 2) NOT NULL CHECK (unit_product_cost >= 0)
);
ALTER TABLE order_items ADD COLUMN IF NOT EXISTS variant_id INTEGER
    REFERENCES product_variants(variant_id);

CREATE TABLE IF NOT EXISTS order_status_history (
    status_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(order_id),
    order_status VARCHAR(20) NOT NULL,
    changed_at TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS refund_history (
    refund_id INTEGER PRIMARY KEY,
    order_item_id INTEGER NOT NULL UNIQUE REFERENCES order_items(order_item_id),
    refund_amount NUMERIC(12, 2) NOT NULL CHECK (refund_amount >= 0),
    refund_date TIMESTAMP NOT NULL,
    reason VARCHAR(100)
);

-- Trigger-populated archives. These survive the full-refresh truncate.
CREATE TABLE IF NOT EXISTS deleted_orders (
    deleted_order_id BIGSERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL,
    order_datetime TIMESTAMP NOT NULL,
    customer_id INTEGER NOT NULL,
    delivery_area VARCHAR(100),
    delivery_id INTEGER,
    order_status VARCHAR(20),
    deleted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
ALTER TABLE deleted_orders ADD COLUMN IF NOT EXISTS order_source VARCHAR(20);

CREATE TABLE IF NOT EXISTS deleted_order_items (
    deleted_item_id BIGSERIAL PRIMARY KEY,
    order_item_id INTEGER NOT NULL,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    variant_id INTEGER,
    quantity INTEGER NOT NULL,
    unit_selling_price NUMERIC(12, 2) NOT NULL,
    discount_amount NUMERIC(12, 2) NOT NULL,
    refund_amount NUMERIC(12, 2) NOT NULL,
    unit_product_cost NUMERIC(12, 2) NOT NULL,
    deleted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Indexes used by dashboard filters and history lookups.
CREATE INDEX IF NOT EXISTS idx_orders_datetime ON orders(order_datetime);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(order_status);
CREATE INDEX IF NOT EXISTS idx_orders_source ON orders(order_source);
CREATE INDEX IF NOT EXISTS idx_orders_delivery_id ON orders(delivery_id);
CREATE INDEX IF NOT EXISTS idx_app_users_username ON app_users(username);
CREATE UNIQUE INDEX IF NOT EXISTS uq_app_users_username_lower
    ON app_users (lower(username));
CREATE INDEX IF NOT EXISTS idx_app_users_customer_id
    ON app_users(customer_id);
CREATE INDEX IF NOT EXISTS idx_order_items_order_id
    ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_product_id
    ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_order_items_variant_id
    ON order_items(variant_id);
CREATE INDEX IF NOT EXISTS idx_products_brand ON products(brand);
CREATE INDEX IF NOT EXISTS idx_products_type ON products(product_type);
CREATE INDEX IF NOT EXISTS idx_variants_product_id
    ON product_variants(product_id);
CREATE INDEX IF NOT EXISTS idx_price_history_customer_id
    ON price_history(customer_id);
CREATE INDEX IF NOT EXISTS idx_status_history_order_id
    ON order_status_history(order_id);
CREATE INDEX IF NOT EXISTS idx_refund_history_item_id
    ON refund_history(order_item_id);

-- Status changes are recorded automatically.
CREATE OR REPLACE FUNCTION log_order_status_change()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.order_status IS DISTINCT FROM NEW.order_status THEN
        INSERT INTO order_status_history
            (order_id, order_status, changed_at)
        VALUES
            (NEW.order_id, NEW.order_status, CURRENT_TIMESTAMP);
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_order_status_change ON orders;
CREATE TRIGGER trg_order_status_change
AFTER UPDATE OF order_status ON orders
FOR EACH ROW EXECUTE FUNCTION log_order_status_change();

-- Refund updates are recorded once per order item, not appended repeatedly.
CREATE OR REPLACE FUNCTION log_refund_change()
RETURNS TRIGGER AS $$
BEGIN
    IF OLD.refund_amount IS DISTINCT FROM NEW.refund_amount THEN
        INSERT INTO refund_history
            (order_item_id, refund_amount, refund_date, reason)
        VALUES
            (
                NEW.order_item_id, NEW.refund_amount, CURRENT_TIMESTAMP,
                'refund update'
            )
        ON CONFLICT (order_item_id) DO UPDATE SET
            refund_amount = EXCLUDED.refund_amount,
            refund_date = EXCLUDED.refund_date,
            reason = EXCLUDED.reason;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_refund_change ON order_items;
CREATE TRIGGER trg_refund_change
AFTER UPDATE OF refund_amount ON order_items
FOR EACH ROW EXECUTE FUNCTION log_refund_change();

-- TRUNCATE does not fire DELETE triggers, so statement-level triggers keep
-- the deleted-order history before the ETL replaces the tables.
CREATE OR REPLACE FUNCTION archive_orders_before_truncate()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO deleted_orders (
        order_id, order_datetime, customer_id, delivery_area,
        delivery_id, order_status, order_source
    )
    SELECT
        order_id, order_datetime, customer_id, delivery_area,
        delivery_id, order_status, order_source
    FROM orders;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_archive_orders ON orders;
CREATE TRIGGER trg_archive_orders
BEFORE TRUNCATE ON orders
FOR EACH STATEMENT EXECUTE FUNCTION archive_orders_before_truncate();

CREATE OR REPLACE FUNCTION archive_order_items_before_truncate()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO deleted_order_items (
        order_item_id, order_id, product_id, variant_id, quantity,
        unit_selling_price, discount_amount, refund_amount, unit_product_cost
    )
    SELECT
        order_item_id, order_id, product_id, variant_id, quantity,
        unit_selling_price, discount_amount, refund_amount, unit_product_cost
    FROM order_items;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_archive_order_items ON order_items;
CREATE TRIGGER trg_archive_order_items
BEFORE TRUNCATE ON order_items
FOR EACH STATEMENT EXECUTE FUNCTION archive_order_items_before_truncate();

-- The safe ETL refresh deletes only generated orders, so row-level triggers
-- archive those rows as well. Web orders are preserved.
CREATE OR REPLACE FUNCTION archive_order_before_delete()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO deleted_orders (
        order_id, order_datetime, customer_id, delivery_area,
        delivery_id, order_status, order_source
    )
    VALUES (
        OLD.order_id, OLD.order_datetime, OLD.customer_id,
        OLD.delivery_area, OLD.delivery_id, OLD.order_status,
        OLD.order_source
    );
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_archive_orders_delete ON orders;
CREATE TRIGGER trg_archive_orders_delete
BEFORE DELETE ON orders
FOR EACH ROW EXECUTE FUNCTION archive_order_before_delete();

CREATE OR REPLACE FUNCTION archive_order_item_before_delete()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO deleted_order_items (
        order_item_id, order_id, product_id, variant_id, quantity,
        unit_selling_price, discount_amount, refund_amount, unit_product_cost
    )
    VALUES (
        OLD.order_item_id, OLD.order_id, OLD.product_id, OLD.variant_id,
        OLD.quantity, OLD.unit_selling_price, OLD.discount_amount,
        OLD.refund_amount, OLD.unit_product_cost
    );
    RETURN OLD;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_archive_order_items_delete ON order_items;
CREATE TRIGGER trg_archive_order_items_delete
BEFORE DELETE ON order_items
FOR EACH ROW EXECUTE FUNCTION archive_order_item_before_delete();
