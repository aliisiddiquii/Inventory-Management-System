USE inventory_management;

DROP VIEW IF EXISTS inventory_summary_view;
CREATE VIEW inventory_summary_view AS
SELECT
    p.product_id,
    p.product_name,
    c.category_name,
    s.supplier_name,
    p.quantity,
    p.unit_price,
    (p.quantity * p.unit_price) AS total_value,
    p.reorder_level,
    p.created_at
FROM products p
JOIN categories c ON c.category_id = p.category_id
JOIN suppliers s ON s.supplier_id = p.supplier_id;

DROP VIEW IF EXISTS low_stock_products_view;
CREATE VIEW low_stock_products_view AS
SELECT
    p.product_id,
    p.product_name,
    c.category_name,
    s.supplier_name,
    p.quantity,
    p.reorder_level,
    (p.reorder_level - p.quantity) AS stock_gap
FROM products p
JOIN categories c ON c.category_id = p.category_id
JOIN suppliers s ON s.supplier_id = p.supplier_id
WHERE p.quantity <= p.reorder_level;
