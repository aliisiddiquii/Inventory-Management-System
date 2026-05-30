USE inventory_management;

DROP TRIGGER IF EXISTS trg_inventory_before_insert;
DELIMITER $$
CREATE TRIGGER trg_inventory_before_insert
BEFORE INSERT ON inventory_transactions
FOR EACH ROW
BEGIN
    DECLARE v_current_qty INT DEFAULT 0;
    DECLARE v_effective_delta INT DEFAULT 0;

    IF NEW.transaction_type = 'IN' AND NEW.quantity <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Stock IN quantity must be positive';
    END IF;

    IF NEW.transaction_type = 'OUT' AND NEW.quantity <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Stock OUT quantity must be positive';
    END IF;

    IF NEW.transaction_type = 'ADJUSTMENT' AND NEW.quantity = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Adjustment quantity cannot be zero';
    END IF;

    SELECT quantity INTO v_current_qty
    FROM products
    WHERE product_id = NEW.product_id
    FOR UPDATE;

    IF NEW.transaction_type = 'IN' THEN
        SET v_effective_delta = NEW.quantity;
    ELSEIF NEW.transaction_type = 'OUT' THEN
        SET v_effective_delta = -NEW.quantity;
    ELSE
        SET v_effective_delta = NEW.quantity;
    END IF;

    IF v_current_qty + v_effective_delta < 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insufficient stock for transaction';
    END IF;
END$$
DELIMITER ;

DROP TRIGGER IF EXISTS trg_inventory_after_insert;
DELIMITER $$
CREATE TRIGGER trg_inventory_after_insert
AFTER INSERT ON inventory_transactions
FOR EACH ROW
BEGIN
    DECLARE v_old_qty INT DEFAULT 0;
    DECLARE v_new_qty INT DEFAULT 0;
    DECLARE v_effective_delta INT DEFAULT 0;

    SELECT quantity INTO v_old_qty
    FROM products
    WHERE product_id = NEW.product_id
    FOR UPDATE;

    IF NEW.transaction_type = 'IN' THEN
        SET v_effective_delta = NEW.quantity;
    ELSEIF NEW.transaction_type = 'OUT' THEN
        SET v_effective_delta = -NEW.quantity;
    ELSE
        SET v_effective_delta = NEW.quantity;
    END IF;

    SET v_new_qty = v_old_qty + v_effective_delta;

    UPDATE products
    SET quantity = v_new_qty
    WHERE product_id = NEW.product_id;

    INSERT INTO inventory_audit_log (
        product_id,
        old_quantity,
        new_quantity,
        change_amount,
        action_type,
        reference_transaction_id,
        changed_by
    )
    VALUES (
        NEW.product_id,
        v_old_qty,
        v_new_qty,
        v_effective_delta,
        NEW.transaction_type,
        NEW.transaction_id,
        'TRIGGER'
    );
END$$
DELIMITER ;
