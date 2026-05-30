import json
import os
from datetime import datetime
from functools import wraps

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, session, url_for
from mysql.connector import Error, pooling
from werkzeug.security import check_password_hash

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-in-production")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "inventory_management"),
}

pool = None


# ----------------------------
# Utility helpers
# ----------------------------
def get_connection():
    global pool
    if pool is None:
        pool = pooling.MySQLConnectionPool(pool_name="inventory_pool", pool_size=10, **DB_CONFIG)
    return pool.get_connection()


def execute_query(query, params=None, fetchone=False, fetchall=False, commit=False):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(query, params or ())
        result = None
        if fetchone:
            result = cursor.fetchone()
        elif fetchall:
            result = cursor.fetchall()
        if commit:
            conn.commit()
            result = cursor.lastrowid
        return result
    finally:
        cursor.close()
        conn.close()


def execute_many(query, data):
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.executemany(query, data)
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please login first.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)

    return wrapper


# ----------------------------
# Authentication
# ----------------------------
@app.route("/", methods=["GET"])
def root():
    return redirect(url_for("dashboard"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        admin = execute_query(
            "SELECT admin_id, username, password_hash FROM admins WHERE username = %s",
            (username,),
            fetchone=True,
        )

        if admin:
            valid = False
            try:
                valid = check_password_hash(admin["password_hash"], password)
            except ValueError:
                # Allows initial plain-text seed password. Replace with hash in production.
                valid = admin["password_hash"] == password

            if valid:
                session["admin_id"] = admin["admin_id"]
                session["admin_username"] = admin["username"]
                flash("Login successful.", "success")
                return redirect(url_for("dashboard"))

        flash("Invalid username or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("Logged out successfully.", "info")
    return redirect(url_for("login"))


# ----------------------------
# Dashboard
# ----------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    stats = {
        "total_products": execute_query("SELECT COUNT(*) AS c FROM products", fetchone=True)["c"],
        "total_categories": execute_query("SELECT COUNT(*) AS c FROM categories", fetchone=True)["c"],
        "low_stock": execute_query(
            "SELECT COUNT(*) AS c FROM low_stock_products_view", fetchone=True
        )["c"],
        "inventory_value": execute_query(
            "SELECT IFNULL(SUM(quantity * unit_price), 0) AS v FROM products", fetchone=True
        )["v"],
    }

    recent_transactions = execute_query(
        """
        SELECT t.transaction_id, p.product_name, t.transaction_type, t.quantity,
               t.transaction_date, t.remarks
        FROM inventory_transactions t
        JOIN products p ON p.product_id = t.product_id
        ORDER BY t.transaction_date DESC
        LIMIT 10
        """,
        fetchall=True,
    )

    return render_template("dashboard.html", stats=stats, recent_transactions=recent_transactions)


# ----------------------------
# Category Management
# ----------------------------
@app.route("/categories")
@login_required
def categories():
    category_list = execute_query(
        "SELECT category_id, category_name, description FROM categories ORDER BY category_name",
        fetchall=True,
    )
    return render_template("categories.html", categories=category_list)


@app.route("/categories/add", methods=["POST"])
@login_required
def add_category():
    name = request.form.get("category_name", "").strip()
    description = request.form.get("description", "").strip()

    if not name:
        flash("Category name is required.", "danger")
        return redirect(url_for("categories"))

    try:
        execute_query(
            "INSERT INTO categories (category_name, description) VALUES (%s, %s)",
            (name, description or None),
            commit=True,
        )
        flash("Category added.", "success")
    except Error as e:
        flash(f"Error adding category: {e}", "danger")

    return redirect(url_for("categories"))


@app.route("/categories/<int:category_id>/update", methods=["POST"])
@login_required
def update_category(category_id):
    name = request.form.get("category_name", "").strip()
    description = request.form.get("description", "").strip()

    if not name:
        flash("Category name is required.", "danger")
        return redirect(url_for("categories"))

    execute_query(
        "UPDATE categories SET category_name = %s, description = %s WHERE category_id = %s",
        (name, description or None, category_id),
        commit=True,
    )
    flash("Category updated.", "success")
    return redirect(url_for("categories"))


@app.route("/categories/<int:category_id>/delete", methods=["POST"])
@login_required
def delete_category(category_id):
    try:
        execute_query(
            "DELETE FROM categories WHERE category_id = %s", (category_id,), commit=True
        )
        flash("Category deleted.", "success")
    except Error as e:
        flash(f"Cannot delete category: {e}", "danger")
    return redirect(url_for("categories"))


# ----------------------------
# Supplier Management
# ----------------------------
@app.route("/suppliers")
@login_required
def suppliers():
    supplier_list = execute_query(
        "SELECT * FROM suppliers ORDER BY supplier_name", fetchall=True
    )
    return render_template("suppliers.html", suppliers=supplier_list)


@app.route("/suppliers/add", methods=["POST"])
@login_required
def add_supplier():
    payload = (
        request.form.get("supplier_name", "").strip(),
        request.form.get("email", "").strip() or None,
        request.form.get("phone", "").strip() or None,
        request.form.get("address", "").strip() or None,
    )

    if not payload[0]:
        flash("Supplier name is required.", "danger")
        return redirect(url_for("suppliers"))

    execute_query(
        """
        INSERT INTO suppliers (supplier_name, email, phone, address)
        VALUES (%s, %s, %s, %s)
        """,
        payload,
        commit=True,
    )
    flash("Supplier added.", "success")
    return redirect(url_for("suppliers"))


@app.route("/suppliers/<int:supplier_id>/update", methods=["POST"])
@login_required
def update_supplier(supplier_id):
    payload = (
        request.form.get("supplier_name", "").strip(),
        request.form.get("email", "").strip() or None,
        request.form.get("phone", "").strip() or None,
        request.form.get("address", "").strip() or None,
        supplier_id,
    )

    execute_query(
        """
        UPDATE suppliers
        SET supplier_name = %s, email = %s, phone = %s, address = %s
        WHERE supplier_id = %s
        """,
        payload,
        commit=True,
    )
    flash("Supplier updated.", "success")
    return redirect(url_for("suppliers"))


@app.route("/suppliers/<int:supplier_id>/delete", methods=["POST"])
@login_required
def delete_supplier(supplier_id):
    try:
        execute_query(
            "DELETE FROM suppliers WHERE supplier_id = %s", (supplier_id,), commit=True
        )
        flash("Supplier deleted.", "success")
    except Error as e:
        flash(f"Cannot delete supplier: {e}", "danger")
    return redirect(url_for("suppliers"))


# ----------------------------
# Product Management
# ----------------------------
@app.route("/products")
@login_required
def products():
    query_text = request.args.get("q", "").strip()
    params = []

    sql = """
    SELECT p.product_id, p.product_name, p.quantity, p.unit_price, p.reorder_level,
           p.created_at, c.category_name, s.supplier_name
    FROM products p
    JOIN categories c ON c.category_id = p.category_id
    JOIN suppliers s ON s.supplier_id = p.supplier_id
    """

    if query_text:
        sql += " WHERE p.product_name LIKE %s OR c.category_name LIKE %s OR s.supplier_name LIKE %s"
        like_q = f"%{query_text}%"
        params = [like_q, like_q, like_q]

    sql += " ORDER BY p.created_at DESC"

    product_list = execute_query(sql, tuple(params), fetchall=True)
    categories_data = execute_query("SELECT * FROM categories ORDER BY category_name", fetchall=True)
    suppliers_data = execute_query("SELECT * FROM suppliers ORDER BY supplier_name", fetchall=True)

    return render_template(
        "products.html",
        products=product_list,
        categories=categories_data,
        suppliers=suppliers_data,
        q=query_text,
    )


@app.route("/products/add", methods=["POST"])
@login_required
def add_product():
    payload = (
        request.form.get("product_name", "").strip(),
        request.form.get("category_id", type=int),
        request.form.get("supplier_id", type=int),
        request.form.get("unit_price", type=float),
        request.form.get("reorder_level", type=int),
    )

    if not payload[0] or not payload[1] or not payload[2] or payload[3] is None or payload[4] is None:
        flash("Please provide all required product fields.", "danger")
        return redirect(url_for("products"))

    execute_query(
        """
        INSERT INTO products (product_name, category_id, supplier_id, unit_price, reorder_level)
        VALUES (%s, %s, %s, %s, %s)
        """,
        payload,
        commit=True,
    )
    flash("Product added.", "success")
    return redirect(url_for("products"))


@app.route("/products/<int:product_id>/update", methods=["POST"])
@login_required
def update_product(product_id):
    payload = (
        request.form.get("product_name", "").strip(),
        request.form.get("category_id", type=int),
        request.form.get("supplier_id", type=int),
        request.form.get("unit_price", type=float),
        request.form.get("reorder_level", type=int),
        product_id,
    )

    execute_query(
        """
        UPDATE products
        SET product_name = %s,
            category_id = %s,
            supplier_id = %s,
            unit_price = %s,
            reorder_level = %s
        WHERE product_id = %s
        """,
        payload,
        commit=True,
    )
    flash("Product updated.", "success")
    return redirect(url_for("products"))


@app.route("/products/<int:product_id>/delete", methods=["POST"])
@login_required
def delete_product(product_id):
    try:
        execute_query("DELETE FROM products WHERE product_id = %s", (product_id,), commit=True)
        flash("Product deleted.", "success")
    except Error as e:
        flash(f"Cannot delete product: {e}", "danger")
    return redirect(url_for("products"))


# ----------------------------
# Inventory Transactions
# ----------------------------
@app.route("/transactions")
@login_required
def transactions():
    transaction_list = execute_query(
        """
        SELECT t.transaction_id, p.product_name, t.transaction_type, t.quantity,
               t.transaction_date, t.remarks
        FROM inventory_transactions t
        JOIN products p ON p.product_id = t.product_id
        ORDER BY t.transaction_date DESC
        LIMIT 200
        """,
        fetchall=True,
    )
    products_data = execute_query(
        "SELECT product_id, product_name, quantity FROM products ORDER BY product_name", fetchall=True
    )
    return render_template(
        "transactions.html", transactions=transaction_list, products=products_data
    )


@app.route("/transactions/add", methods=["POST"])
@login_required
def add_transaction():
    product_id = request.form.get("product_id", type=int)
    transaction_type = request.form.get("transaction_type", "").strip().upper()
    quantity = request.form.get("quantity", type=int)
    remarks = request.form.get("remarks", "").strip() or None

    if not product_id or transaction_type not in {"IN", "OUT", "ADJUSTMENT"} or quantity is None:
        flash("Invalid transaction input.", "danger")
        return redirect(url_for("transactions"))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO inventory_transactions (product_id, transaction_type, quantity, remarks)
            VALUES (%s, %s, %s, %s)
            """,
            (product_id, transaction_type, quantity, remarks),
        )
        conn.commit()
        flash("Transaction recorded.", "success")
    except Error as e:
        conn.rollback()
        flash(f"Transaction failed: {e}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("transactions"))


# ----------------------------
# Purchase Orders
# ----------------------------
@app.route("/purchase-orders")
@login_required
def purchase_orders():
    po_list = execute_query(
        """
        SELECT po.purchase_order_id, s.supplier_name, po.order_date, po.expected_date,
               po.status, po.remarks,
               IFNULL(SUM(poi.quantity_ordered * poi.unit_cost), 0) AS total_amount
        FROM purchase_orders po
        JOIN suppliers s ON s.supplier_id = po.supplier_id
        LEFT JOIN purchase_order_items poi ON poi.purchase_order_id = po.purchase_order_id
        GROUP BY po.purchase_order_id, s.supplier_name, po.order_date, po.expected_date, po.status, po.remarks
        ORDER BY po.order_date DESC
        """,
        fetchall=True,
    )

    suppliers_data = execute_query("SELECT * FROM suppliers ORDER BY supplier_name", fetchall=True)
    products_data = execute_query(
        "SELECT product_id, product_name, unit_price FROM products ORDER BY product_name", fetchall=True
    )

    return render_template(
        "purchase_orders.html",
        purchase_orders=po_list,
        suppliers=suppliers_data,
        products=products_data,
    )


@app.route("/purchase-orders/add", methods=["POST"])
@login_required
def add_purchase_order():
    supplier_id = request.form.get("supplier_id", type=int)
    expected_date = request.form.get("expected_date") or None
    remarks = request.form.get("remarks", "").strip() or None
    items_raw = request.form.get("items", "[]")

    try:
        items = json.loads(items_raw)
    except json.JSONDecodeError:
        flash("Invalid purchase order items.", "danger")
        return redirect(url_for("purchase_orders"))

    if not supplier_id or not items:
        flash("Supplier and at least one item are required.", "danger")
        return redirect(url_for("purchase_orders"))

    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO purchase_orders (supplier_id, expected_date, status, remarks)
            VALUES (%s, %s, 'PENDING', %s)
            """,
            (supplier_id, expected_date, remarks),
        )
        po_id = cursor.lastrowid

        item_rows = []
        for item in items:
            product_id = int(item.get("product_id", 0))
            quantity_ordered = int(item.get("quantity_ordered", 0))
            unit_cost = float(item.get("unit_cost", 0))
            if product_id <= 0 or quantity_ordered <= 0 or unit_cost < 0:
                raise ValueError("Invalid item values")
            item_rows.append((po_id, product_id, quantity_ordered, unit_cost))

        cursor.executemany(
            """
            INSERT INTO purchase_order_items (purchase_order_id, product_id, quantity_ordered, unit_cost)
            VALUES (%s, %s, %s, %s)
            """,
            item_rows,
        )

        conn.commit()
        flash("Purchase order created.", "success")
    except (Error, ValueError) as e:
        conn.rollback()
        flash(f"Failed to create purchase order: {e}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("purchase_orders"))


@app.route("/purchase-orders/<int:po_id>/receive", methods=["POST"])
@login_required
def receive_purchase_order(po_id):
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.callproc("sp_receive_purchase_order", [po_id, f"PO {po_id} received on {datetime.now():%Y-%m-%d %H:%M}"])
        conn.commit()
        flash("Purchase order received and stock updated.", "success")
    except Error as e:
        conn.rollback()
        flash(f"Failed to receive PO: {e}", "danger")
    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("purchase_orders"))


# ----------------------------
# Reports
# ----------------------------
@app.route("/reports")
@login_required
def reports():
    inventory_report = execute_query(
        "SELECT * FROM inventory_summary_view ORDER BY product_name", fetchall=True
    )
    supplier_report = execute_query(
        """
        SELECT s.supplier_id, s.supplier_name,
               COUNT(DISTINCT p.product_id) AS products_supplied,
               IFNULL(SUM(p.quantity * p.unit_price), 0) AS supplied_inventory_value
        FROM suppliers s
        LEFT JOIN products p ON p.supplier_id = s.supplier_id
        GROUP BY s.supplier_id, s.supplier_name
        ORDER BY supplied_inventory_value DESC
        """,
        fetchall=True,
    )
    transaction_report = execute_query(
        """
        SELECT t.transaction_date, p.product_name, t.transaction_type, t.quantity, t.remarks
        FROM inventory_transactions t
        JOIN products p ON p.product_id = t.product_id
        ORDER BY t.transaction_date DESC
        LIMIT 200
        """,
        fetchall=True,
    )
    low_stock_report = execute_query(
        "SELECT * FROM low_stock_products_view ORDER BY stock_gap DESC", fetchall=True
    )

    advanced_queries = {
        "top_selling": execute_query(
            """
            SELECT p.product_id, p.product_name, SUM(t.quantity) AS sold_quantity
            FROM inventory_transactions t
            JOIN products p ON p.product_id = t.product_id
            WHERE t.transaction_type = 'OUT'
            GROUP BY p.product_id, p.product_name
            ORDER BY sold_quantity DESC
            LIMIT 10
            """,
            fetchall=True,
        ),
        "never_sold": execute_query(
            """
            SELECT p.product_id, p.product_name, p.quantity
            FROM products p
            LEFT JOIN inventory_transactions t
              ON t.product_id = p.product_id AND t.transaction_type = 'OUT'
            WHERE t.transaction_id IS NULL
            ORDER BY p.product_name
            """,
            fetchall=True,
        ),
        "monthly_movement": execute_query(
            """
            SELECT DATE_FORMAT(transaction_date, '%Y-%m') AS month,
                   SUM(CASE WHEN transaction_type = 'IN' THEN quantity ELSE 0 END) AS total_in,
                   SUM(CASE WHEN transaction_type = 'OUT' THEN quantity ELSE 0 END) AS total_out,
                   SUM(CASE WHEN transaction_type = 'ADJUSTMENT' THEN quantity ELSE 0 END) AS adjustments
            FROM inventory_transactions
            GROUP BY DATE_FORMAT(transaction_date, '%Y-%m')
            ORDER BY month DESC
            """,
            fetchall=True,
        ),
        "supplier_performance": execute_query(
            """
            SELECT s.supplier_id, s.supplier_name,
                   COUNT(DISTINCT po.purchase_order_id) AS total_purchase_orders,
                   IFNULL(SUM(poi.quantity_ordered * poi.unit_cost), 0) AS total_procurement_value,
                   IFNULL(AVG(DATEDIFF(COALESCE(po.expected_date, po.order_date), po.order_date)), 0) AS avg_expected_lead_days
            FROM suppliers s
            LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
            LEFT JOIN purchase_order_items poi ON poi.purchase_order_id = po.purchase_order_id
            GROUP BY s.supplier_id, s.supplier_name
            ORDER BY total_procurement_value DESC
            """,
            fetchall=True,
        ),
    }

    return render_template(
        "reports.html",
        inventory_report=inventory_report,
        supplier_report=supplier_report,
        transaction_report=transaction_report,
        low_stock_report=low_stock_report,
        advanced_queries=advanced_queries,
    )


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404


@app.errorhandler(500)
def internal_error(_):
    return render_template("500.html"), 500


if __name__ == "__main__":
    app.run(debug=True)
