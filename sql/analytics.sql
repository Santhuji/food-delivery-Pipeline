-- Analytics view consumed by the dashboard.
--
-- Cancellation, refund, units, cost, and profit rules live here once. The
-- view joins the normalized customer, product-variant, and delivery-agent
-- dimensions so every consumer sees the same labels.
CREATE OR REPLACE VIEW order_item_metrics AS
WITH item_metrics AS (
    SELECT
        o.order_id,
        oi.order_item_id,
        o.order_datetime,
        o.customer_id,
        o.delivery_area,
        o.delivery_id,
        o.order_status,
        o.order_source,
        oi.product_id,
        oi.variant_id,
        oi.quantity,
        oi.unit_selling_price,
        oi.unit_product_cost,
        oi.discount_amount,
        oi.refund_amount,
        (oi.quantity * oi.unit_selling_price) AS gross_sales,
        GREATEST(
            0,
            (oi.quantity * oi.unit_selling_price)
            - oi.discount_amount
            - oi.refund_amount
        ) AS net_sales,
        CASE
            WHEN o.order_status = 'delivered'
            THEN oi.quantity * oi.unit_product_cost
            ELSE 0
        END AS product_cost,
        CASE
            WHEN o.order_status = 'delivered' THEN oi.quantity
            ELSE 0
        END AS units_sold
    FROM orders o
    JOIN order_items oi
        ON o.order_id = oi.order_id
    WHERE o.order_status <> 'cancelled'
)
SELECT
    m.order_id,
    m.order_item_id,
    m.order_datetime,
    c.customer_id,
    c.customer_name,
    c.customer_address,
    m.delivery_area,
    m.delivery_id,
    COALESCE(da.delivery_name, 'Unassigned') AS delivery_agent_name,
    m.order_status,
    m.order_source,
    p.product_id,
    p.product_name,
    p.brand,
    p.product_type,
    pv.variant_id,
    pv.variant_name,
    pv.quantity_grams,
    m.quantity,
    (m.quantity * pv.quantity_grams) AS total_grams,
    m.unit_selling_price,
    m.unit_product_cost,
    m.gross_sales,
    m.discount_amount,
    m.refund_amount,
    m.net_sales,
    m.product_cost,
    CASE
        WHEN m.order_status = 'delivered'
        THEN m.net_sales - m.product_cost
        ELSE 0
    END AS product_profit,
    m.units_sold
FROM item_metrics m
JOIN customers c
    ON m.customer_id = c.customer_id
LEFT JOIN delivery_agents da
    ON m.delivery_id = da.delivery_id
JOIN products p
    ON m.product_id = p.product_id
JOIN product_variants pv
    ON m.variant_id = pv.variant_id;
