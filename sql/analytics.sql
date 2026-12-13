-- Analytics view consumed by the dashboard.
--
-- The cancellation rule lives here, once. The dashboard and any future
-- consumer query this view directly; they do not repeat the filter in Python.
-- Cancelled orders are excluded entirely, while returned orders remain and
-- contribute their refund-adjusted net sales (but no delivered units/cost).
CREATE OR REPLACE VIEW order_item_metrics AS
SELECT
    o.order_id,
    oi.order_item_id,
    o.order_datetime,
    o.customer_id,
    o.delivery_area,
    o.order_status,
    p.product_id,
    p.product_name,
    p.brand,
    p.product_type,
    oi.quantity,
    oi.unit_selling_price,
    oi.unit_product_cost,

    oi.quantity * oi.unit_selling_price AS gross_sales,

    oi.discount_amount,
    oi.refund_amount,

    GREATEST(
        0,
        oi.quantity * oi.unit_selling_price
        - oi.discount_amount
        - oi.refund_amount
    ) AS net_sales,

    -- Cost is recognised only for delivered orders. Returned orders have no
    -- unit cost in this model because their revenue is already refund-driven.
    CASE
        WHEN o.order_status = 'delivered'
        THEN oi.quantity * oi.unit_product_cost
        ELSE 0
    END AS product_cost,

    GREATEST(
        0,
        oi.quantity * oi.unit_selling_price
        - oi.discount_amount
        - oi.refund_amount
    ) - CASE
        WHEN o.order_status = 'delivered'
        THEN oi.quantity * oi.unit_product_cost
        ELSE 0
    END AS product_profit,

    -- Units count only when the order was delivered, not merely placed.
    CASE
        WHEN o.order_status = 'delivered' THEN oi.quantity
        ELSE 0
    END AS units_sold

FROM orders o
JOIN order_items oi
    ON o.order_id = oi.order_id
JOIN products p
    ON oi.product_id = p.product_id
WHERE o.order_status <> 'cancelled';
