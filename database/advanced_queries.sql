USE inventory_management;

-- 1) Top selling products
SELECT
    p.product_id,
    p.product_name,
    SUM(t.quantity) AS sold_quantity
FROM inventory_transactions t
JOIN products p ON p.product_id = t.product_id
WHERE t.transaction_type = 'OUT'
GROUP BY p.product_id, p.product_name
ORDER BY sold_quantity DESC
LIMIT 10;

-- 2) Products never sold
SELECT
    p.product_id,
    p.product_name,
    p.quantity,
    p.unit_price
FROM products p
LEFT JOIN inventory_transactions t
    ON t.product_id = p.product_id
    AND t.transaction_type = 'OUT'
WHERE t.transaction_id IS NULL
ORDER BY p.product_name;

-- 3) Monthly inventory movement
SELECT
    DATE_FORMAT(transaction_date, '%Y-%m') AS month,
    SUM(CASE WHEN transaction_type = 'IN' THEN quantity ELSE 0 END) AS total_in,
    SUM(CASE WHEN transaction_type = 'OUT' THEN quantity ELSE 0 END) AS total_out,
    SUM(CASE WHEN transaction_type = 'ADJUSTMENT' THEN quantity ELSE 0 END) AS adjustment_net
FROM inventory_transactions
GROUP BY DATE_FORMAT(transaction_date, '%Y-%m')
ORDER BY month DESC;

-- 4) Supplier performance report
SELECT
    s.supplier_id,
    s.supplier_name,
    COUNT(DISTINCT po.purchase_order_id) AS total_pos,
    IFNULL(SUM(poi.quantity_ordered * poi.unit_cost), 0) AS procurement_value,
    IFNULL(AVG(DATEDIFF(COALESCE(po.expected_date, po.order_date), po.order_date)), 0) AS avg_expected_lead_days,
    COUNT(DISTINCT p.product_id) AS products_supported
FROM suppliers s
LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
LEFT JOIN purchase_order_items poi ON poi.purchase_order_id = po.purchase_order_id
LEFT JOIN products p ON p.supplier_id = s.supplier_id
GROUP BY s.supplier_id, s.supplier_name
ORDER BY procurement_value DESC;
