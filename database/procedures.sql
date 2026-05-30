USE inventory_management;

DROP PROCEDURE IF EXISTS sp_add_inventory;
DELIMITER $$
CREATE PROCEDURE sp_add_inventory(
    IN p_product_id INT,
    IN p_quantity INT,
    IN p_remarks VARCHAR(255)
)
BEGIN
    IF p_quantity <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Quantity must be > 0 for add inventory';
    END IF;

    INSERT INTO inventory_transactions (product_id, transaction_type, quantity, remarks)
    VALUES (p_product_id, 'IN', p_quantity, p_remarks);
END$$
DELIMITER ;

DROP PROCEDURE IF EXISTS sp_reduce_inventory;
DELIMITER $$
CREATE PROCEDURE sp_reduce_inventory(
    IN p_product_id INT,
    IN p_quantity INT,
    IN p_remarks VARCHAR(255)
)
BEGIN
    IF p_quantity <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Quantity must be > 0 for reduce inventory';
    END IF;

    INSERT INTO inventory_transactions (product_id, transaction_type, quantity, remarks)
    VALUES (p_product_id, 'OUT', p_quantity, p_remarks);
END$$
DELIMITER ;

DROP PROCEDURE IF EXISTS sp_generate_inventory_summary;
DELIMITER $$
CREATE PROCEDURE sp_generate_inventory_summary()
BEGIN
    SELECT *
    FROM inventory_summary_view
    ORDER BY total_value DESC, product_name;
END$$
DELIMITER ;

DROP PROCEDURE IF EXISTS sp_receive_purchase_order;
DELIMITER $$
CREATE PROCEDURE sp_receive_purchase_order(
    IN p_purchase_order_id BIGINT,
    IN p_remarks VARCHAR(255)
)
BEGIN
    DECLARE done INT DEFAULT FALSE;
    DECLARE v_product_id INT;
    DECLARE v_qty_ordered INT;

    DECLARE cur CURSOR FOR
        SELECT product_id, quantity_ordered
        FROM purchase_order_items
        WHERE purchase_order_id = p_purchase_order_id;

    DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = TRUE;

    IF (SELECT status FROM purchase_orders WHERE purchase_order_id = p_purchase_order_id) <> 'PENDING' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Purchase order must be in PENDING status';
    END IF;

    START TRANSACTION;

    OPEN cur;
    read_loop: LOOP
        FETCH cur INTO v_product_id, v_qty_ordered;
        IF done THEN
            LEAVE read_loop;
        END IF;

        INSERT INTO inventory_transactions (product_id, transaction_type, quantity, remarks)
        VALUES (v_product_id, 'IN', v_qty_ordered, p_remarks);
    END LOOP;
    CLOSE cur;

    UPDATE purchase_order_items
    SET quantity_received = quantity_ordered
    WHERE purchase_order_id = p_purchase_order_id;

    UPDATE purchase_orders
    SET status = 'RECEIVED'
    WHERE purchase_order_id = p_purchase_order_id;

    COMMIT;
END$$
DELIMITER ;
