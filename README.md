# Real-Time Inventory Management System

A production-style Inventory Management System focused on **database engineering** for a Computer Engineering student portfolio targeting **Database Engineer** and **Data Engineer** roles.

## Project Overview
This project manages warehouse inventory in real time using transaction-driven stock updates. It includes authentication, product and supplier management, purchase orders, dashboards, and reporting with advanced SQL.

## Tech Stack
- Frontend: HTML, CSS, Bootstrap 5, JavaScript
- Backend: Python Flask
- Database: MySQL
- ORM: Not used intentionally (raw SQL for strong DB focus)
- DB Tooling: MySQL Workbench

## Features
1. Authentication
   - Admin login/logout
   - Session management
2. Product Management
   - Add, update, delete, search products
   - Product categories
3. Supplier Management
   - Add, update, delete suppliers
4. Inventory Transactions
   - Stock IN, OUT, and ADJUSTMENT
   - Automatic stock updates through triggers
5. Purchase Orders
   - Create PO with line items
   - Receive PO and auto-post inventory transactions
6. Dashboard
   - Total products
   - Total categories
   - Low stock products
   - Recent transactions
   - Inventory value
7. Reports
   - Inventory report
   - Supplier report
   - Transaction report
   - Low stock report
   - Advanced SQL reports

## ER Diagram
- Mermaid source shown below (export to PNG into `docs/ER_Diagram.png`):

```mermaid
erDiagram
    ADMINS ||--o{ INVENTORY_AUDIT_LOG : records
    CATEGORIES ||--o{ PRODUCTS : categorizes
    SUPPLIERS ||--o{ PRODUCTS : supplies
    PRODUCTS ||--o{ INVENTORY_TRANSACTIONS : moves
    SUPPLIERS ||--o{ PURCHASE_ORDERS : receives
    PURCHASE_ORDERS ||--o{ PURCHASE_ORDER_ITEMS : contains
    PRODUCTS ||--o{ PURCHASE_ORDER_ITEMS : ordered
    PRODUCTS ||--o{ INVENTORY_AUDIT_LOG : audited
```

## Database Schema
SQL scripts are in [database/schema.sql](database/schema.sql), [database/triggers.sql](database/triggers.sql), [database/procedures.sql](database/procedures.sql), [database/views.sql](database/views.sql), and [database/sample_data.sql](database/sample_data.sql).

### Core Tables
- `admins`
- `categories`
- `suppliers`
- `products`
- `inventory_transactions`
- `purchase_orders`
- `purchase_order_items`
- `inventory_audit_log`

## SQL Concepts Used
- 3NF normalization
- Primary keys, foreign keys, constraints
- Views
  - `inventory_summary_view`
  - `low_stock_products_view`
- Stored procedures
  - `sp_add_inventory`
  - `sp_reduce_inventory`
  - `sp_generate_inventory_summary`
  - `sp_receive_purchase_order`
- Triggers
  - `trg_inventory_before_insert`
  - `trg_inventory_after_insert`
- Indexing
  - `products(product_name)`
  - `inventory_transactions(transaction_date)`
  - `products(supplier_id)`
- Advanced queries
  - Top selling products
  - Products never sold
  - Monthly inventory movement
  - Supplier performance

## Performance Optimization Techniques
- Indexes on search/filter/join columns
- Aggregate-heavy reporting via materialized logic using views
- Reduced application-side loops by pushing analytics to SQL
- Atomic stock updates with trigger-based enforcement
- Transaction handling for purchase order receiving

## Setup Instructions
1. Clone/download this project.
2. Create Python environment and install dependencies:
   - `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set your MySQL credentials.
4. In MySQL Workbench, run scripts in order:
   1. `database/schema.sql`
   2. `database/views.sql`
   3. `database/triggers.sql`
   4. `database/procedures.sql`
   5. `database/sample_data.sql`
5. Start Flask app:
   - `python app.py`
6. Open browser:
   - `http://127.0.0.1:5000`

### Default Admin Login
- Username: `admin`
- Password: `Admin@123`

## Sample Data Coverage
- 100 products
- 20 suppliers
- 700 transactions (exceeds required 500)

## Database Backup Script
- Windows: [database/backup_inventory.bat](database/backup_inventory.bat)
- Linux/macOS: [database/backup_inventory.sh](database/backup_inventory.sh)

## Screenshots
Store project screenshots in [screenshots/](screenshots/) and update this README with image links.

## Project Structure

```
Inventory_Management_System/
│
├── app.py
├── requirements.txt
├── .env.example
├── database/
│   ├── schema.sql
│   ├── procedures.sql
│   ├── triggers.sql
│   ├── views.sql
│   ├── sample_data.sql
│   ├── advanced_queries.sql
│   ├── backup_inventory.bat
│   └── backup_inventory.sh
│
├── templates/
├── static/
├── screenshots/
├── README.md
└── docs/
    ├── ER_Diagram.png
    ├── Database_Design.pdf
    └── Database_Design.md
```
