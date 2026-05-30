USE inventory_management;

-- ----------------------------
-- Categories
-- ----------------------------
INSERT INTO categories (category_name, description) VALUES
('Processors', 'CPU units for desktop and servers'),
('Motherboards', 'ATX and micro-ATX boards'),
('Memory', 'RAM modules'),
('Storage', 'SSD and HDD devices'),
('Power Supplies', 'SMPS and power modules'),
('Networking', 'Routers, switches, and network cards'),
('Peripherals', 'Keyboard, mouse, monitor accessories'),
('Embedded Systems', 'Microcontrollers and dev kits');

-- ----------------------------
-- 20 Suppliers
-- ----------------------------
INSERT INTO suppliers (supplier_name, email, phone, address) VALUES
('TechSource Distributors', 'contact01@supplier.com', '+1-555-1001', 'Austin, TX'),
('Prime Silicon Traders', 'contact02@supplier.com', '+1-555-1002', 'San Jose, CA'),
('NextGen Hardware Co.', 'contact03@supplier.com', '+1-555-1003', 'Seattle, WA'),
('CoreCompute Supplies', 'contact04@supplier.com', '+1-555-1004', 'Boston, MA'),
('DataRack Components', 'contact05@supplier.com', '+1-555-1005', 'Newark, NJ'),
('Matrix Electronics', 'contact06@supplier.com', '+1-555-1006', 'Chicago, IL'),
('NorthBridge Tech', 'contact07@supplier.com', '+1-555-1007', 'Denver, CO'),
('SouthWire Devices', 'contact08@supplier.com', '+1-555-1008', 'Miami, FL'),
('Quantum Parts Hub', 'contact09@supplier.com', '+1-555-1009', 'Phoenix, AZ'),
('ByteWave Wholesale', 'contact10@supplier.com', '+1-555-1010', 'Portland, OR'),
('Digital Axis Supply', 'contact11@supplier.com', '+1-555-1011', 'Dallas, TX'),
('ComputeLine Global', 'contact12@supplier.com', '+1-555-1012', 'Atlanta, GA'),
('RackPro Industrial', 'contact13@supplier.com', '+1-555-1013', 'Detroit, MI'),
('HexaBoard Components', 'contact14@supplier.com', '+1-555-1014', 'San Diego, CA'),
('ChipWorks Trading', 'contact15@supplier.com', '+1-555-1015', 'Las Vegas, NV'),
('SignalPath Supplies', 'contact16@supplier.com', '+1-555-1016', 'Raleigh, NC'),
('NodeGrid Electronics', 'contact17@supplier.com', '+1-555-1017', 'Columbus, OH'),
('PowerPulse Systems', 'contact18@supplier.com', '+1-555-1018', 'Houston, TX'),
('CircuitPoint Partners', 'contact19@supplier.com', '+1-555-1019', 'Salt Lake City, UT'),
('InfraCore Technologies', 'contact20@supplier.com', '+1-555-1020', 'Minneapolis, MN');

-- ----------------------------
-- 100 Products
-- ----------------------------
WITH RECURSIVE seq AS (
    SELECT 1 AS n
    UNION ALL
    SELECT n + 1 FROM seq WHERE n < 100
)
INSERT INTO products (product_name, category_id, supplier_id, quantity, unit_price, reorder_level)
SELECT
    CONCAT('CE-Product-', LPAD(n, 3, '0')),
    1 + ((n - 1) % 8),
    1 + ((n - 1) % 20),
    0,
    ROUND(20 + (n * 3.15), 2),
    10 + ((n - 1) % 25)
FROM seq;

-- ----------------------------
-- Purchase Orders + Items
-- ----------------------------
INSERT INTO purchase_orders (supplier_id, order_date, expected_date, status, remarks)
VALUES
(1, NOW() - INTERVAL 15 DAY, CURDATE() - INTERVAL 8 DAY, 'RECEIVED', 'Initial procurement batch A'),
(2, NOW() - INTERVAL 12 DAY, CURDATE() - INTERVAL 4 DAY, 'RECEIVED', 'Initial procurement batch B'),
(3, NOW() - INTERVAL 4 DAY, CURDATE() + INTERVAL 3 DAY, 'PENDING', 'Upcoming replenishment');

INSERT INTO purchase_order_items (purchase_order_id, product_id, quantity_ordered, quantity_received, unit_cost) VALUES
(1, 1, 40, 40, 22.50), (1, 2, 35, 35, 25.00), (1, 3, 50, 50, 28.75),
(2, 10, 45, 45, 35.10), (2, 11, 30, 30, 38.40), (2, 12, 25, 25, 42.00),
(3, 20, 60, 0, 75.00), (3, 21, 55, 0, 78.20), (3, 22, 40, 0, 80.50);

-- ----------------------------
-- Transactions (>= 500)
-- Trigger automatically updates product.quantity
-- ----------------------------

-- 100 baseline IN transactions (one per product)
INSERT INTO inventory_transactions (product_id, transaction_type, quantity, transaction_date, remarks)
SELECT
    p.product_id,
    'IN',
    50,
    NOW() - INTERVAL (p.product_id % 30) DAY,
    'Baseline opening stock'
FROM products p;

-- 400 additional IN transactions
WITH RECURSIVE seq_in AS (
    SELECT 1 AS n
    UNION ALL
    SELECT n + 1 FROM seq_in WHERE n < 400
)
INSERT INTO inventory_transactions (product_id, transaction_type, quantity, transaction_date, remarks)
SELECT
    1 + ((n - 1) % 100) AS product_id,
    'IN',
    5 + ((n - 1) % 20) AS quantity,
    NOW() - INTERVAL ((n - 1) % 120) DAY,
    'Routine stock in'
FROM seq_in;

-- 150 OUT transactions
WITH RECURSIVE seq_out AS (
    SELECT 1 AS n
    UNION ALL
    SELECT n + 1 FROM seq_out WHERE n < 150
)
INSERT INTO inventory_transactions (product_id, transaction_type, quantity, transaction_date, remarks)
SELECT
    1 + ((n - 1) % 100) AS product_id,
    'OUT',
    3 + ((n - 1) % 8) AS quantity,
    NOW() - INTERVAL ((n - 1) % 90) DAY,
    'Warehouse dispatch'
FROM seq_out;

-- 50 ADJUSTMENT transactions (+/-)
WITH RECURSIVE seq_adj AS (
    SELECT 1 AS n
    UNION ALL
    SELECT n + 1 FROM seq_adj WHERE n < 50
)
INSERT INTO inventory_transactions (product_id, transaction_type, quantity, transaction_date, remarks)
SELECT
    1 + ((n - 1) % 100) AS product_id,
    'ADJUSTMENT',
    CASE WHEN MOD(n, 2) = 0 THEN 2 ELSE -1 END AS quantity,
    NOW() - INTERVAL ((n - 1) % 60) DAY,
    'Cycle count adjustment'
FROM seq_adj;

-- Total inserted transactions here: 700
