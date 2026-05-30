# Database Design Notes

## Normalization (3NF)
1. **1NF**: Atomic fields, no repeating groups.
2. **2NF**: Non-key attributes depend on full primary keys (especially in `purchase_order_items`).
3. **3NF**: Removed transitive dependencies by separating `categories`, `suppliers`, `products`, `purchase_orders`, and transaction facts.

## Entities
- `admins`
- `categories`
- `suppliers`
- `products`
- `inventory_transactions`
- `purchase_orders`
- `purchase_order_items`
- `inventory_audit_log`

## Integrity Rules
- Foreign keys enforce referential integrity.
- CHECK constraints for non-negative values and valid business rules.
- Trigger logic prevents stock from going negative.

## Performance
- Indexed `products.product_name`, `inventory_transactions.transaction_date`, and `products.supplier_id` as required.
- Additional composite indexes for frequently joined/reporting columns.
