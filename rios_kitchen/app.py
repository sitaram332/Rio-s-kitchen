from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3, os
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-before-deployment")
DB = os.path.join(os.path.dirname(__file__), "rios_kitchen.db")

MENU = [
    {"id": 1, "name": "Rayalaseema Chicken Fry", "category": "Starters", "price": 249, "desc": "Spicy, rustic Andhra-style chicken fry.", "image": "https://images.unsplash.com/photo-1604908176997-125f25cc6f3d?w=900"},
    {"id": 2, "name": "Military Chicken Meals", "category": "Meals", "price": 299, "desc": "A hearty meal with rice, curry and traditional sides.", "image": "https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=900"},
    {"id": 3, "name": "Country Chicken Curry", "category": "Curries", "price": 329, "desc": "Slow-cooked country chicken in a bold masala.", "image": "https://images.unsplash.com/photo-1603894584373-5ac82b2ae398?w=900"},
    {"id": 4, "name": "Gongura Mutton", "category": "Curries", "price": 379, "desc": "Tender mutton cooked with tangy gongura leaves.", "image": "https://images.unsplash.com/photo-1545247181-516773cae754?w=900"},
    {"id": 5, "name": "Chicken Biryani", "category": "Biryani", "price": 269, "desc": "Fragrant basmati rice layered with chicken and spices.", "image": ""image": "https://images.openai.com/static-rsc-4/V0HyXPzOdmBL0hiUjAFfgaDmuCIvwXw1C7JT2i6QYg7Peoqai8WlWVyK2sJIJKeaIp6gl4594bNUmco6BgPeGgHUzXHw10zWqknnhmwkYAk36wB3QH8_vfQXZJ6vMITKqI7ry084qxpxX2umvm9u88H5O_ZtkVNFwhahsMOZZVmlAysvMkHOgK9sVFJNaQN7?purpose=fullsiz""},
    {"id": 6, "name": "Veg Meals", "category": "Meals", "price": 179, "desc": "A comforting Andhra vegetarian thali.", "image": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=900"},
]

def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'customer')""")
        con.execute("""CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            customer_name TEXT NOT NULL, items TEXT NOT NULL, total INTEGER NOT NULL,
            address TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'Received',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        if not con.execute("SELECT id FROM users WHERE email=?", ("admin@rioskitchen.com",)).fetchone():
            con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                        ("Rio's Kitchen Admin", "admin@rioskitchen.com",
                         generate_password_hash("RioAdmin@123"), "admin"))
        if not con.execute("SELECT id FROM users WHERE email=?", ("customer@example.com",)).fetchone():
            con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,?)",
                        ("Demo Customer", "customer@example.com",
                         generate_password_hash("Customer@123"), "customer"))

def login_required(role=None):
    def deco(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if not session.get("user_id"):
                flash("Please log in to continue.", "error")
                return redirect(url_for("login"))
            if role and session.get("role") != role:
                flash("You do not have permission to view that page.", "error")
                return redirect(url_for("home"))
            return fn(*args, **kwargs)
        return wrapped
    return deco

@app.context_processor
def common():
    return {"cart_count": sum(session.get("cart", {}).values())}

@app.route("/")
def home():
    return render_template("index.html", menu=MENU)

@app.route("/menu")
def menu():
    return render_template("menu.html", menu=MENU)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name, email, password = request.form["name"].strip(), request.form["email"].lower().strip(), request.form["password"]
        if len(password) < 8:
            flash("Use a password with at least 8 characters.", "error")
        else:
            try:
                with db() as con:
                    con.execute("INSERT INTO users(name,email,password,role) VALUES(?,?,?,'customer')",
                                (name, email, generate_password_hash(password)))
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError:
                flash("That email is already registered.", "error")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].lower().strip()
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], request.form["password"]):
            session.clear()
            session.update(user_id=user["id"], name=user["name"], role=user["role"], cart={})
            return redirect(url_for("admin") if user["role"] == "admin" else url_for("home"))
        flash("Incorrect email or password.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("home"))

@app.route("/add/<int:item_id>", methods=["POST"])
def add_to_cart(item_id):
    if not any(x["id"] == item_id for x in MENU):
        return redirect(url_for("menu"))
    cart = session.get("cart", {})
    cart[str(item_id)] = cart.get(str(item_id), 0) + 1
    session["cart"] = cart
    flash("Added to your cart.", "success")
    return redirect(request.referrer or url_for("menu"))

@app.route("/cart")
def cart():
    cart_data, total = [], 0
    for item in MENU:
        qty = session.get("cart", {}).get(str(item["id"]), 0)
        if qty:
            subtotal = qty * item["price"]
            total += subtotal
            cart_data.append({**item, "qty": qty, "subtotal": subtotal})
    return render_template("cart.html", items=cart_data, total=total)

@app.route("/update-cart", methods=["POST"])
def update_cart():
    cart = {}
    for key, value in request.form.items():
        try:
            qty = max(0, min(20, int(value)))
            if qty: cart[key] = qty
        except ValueError:
            pass
    session["cart"] = cart
    return redirect(url_for("cart"))

@app.route("/checkout", methods=["GET", "POST"])
@login_required("customer")
def checkout():
    cart_items = []
    total = 0
    for item in MENU:
        qty = session.get("cart", {}).get(str(item["id"]), 0)
        if qty:
            cart_items.append(f'{item["name"]} x {qty}')
            total += item["price"] * qty
    if not cart_items:
        flash("Your cart is empty.", "error")
        return redirect(url_for("menu"))
    if request.method == "POST":
        address = request.form["address"].strip()
        if not address:
            flash("Please enter a delivery address.", "error")
        else:
            with db() as con:
                con.execute("INSERT INTO orders(user_id,customer_name,items,total,address) VALUES(?,?,?,?,?)",
                            (session["user_id"], session["name"], ", ".join(cart_items), total, address))
            session["cart"] = {}
            flash("Order placed successfully! The kitchen has received it.", "success")
            return redirect(url_for("my_orders"))
    return render_template("checkout.html", items=cart_items, total=total)

@app.route("/my-orders")
@login_required("customer")
def my_orders():
    with db() as con:
        orders = con.execute("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC", (session["user_id"],)).fetchall()
    return render_template("orders.html", orders=orders, admin_view=False)

@app.route("/admin")
@login_required("admin")
def admin():
    with db() as con:
        orders = con.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()
        customers = con.execute("SELECT COUNT(*) AS n FROM users WHERE role='customer'").fetchone()["n"]
    revenue = sum(o["total"] for o in orders if o["status"] != "Cancelled")
    return render_template("admin.html", orders=orders, customers=customers, revenue=revenue)

@app.route("/admin/status/<int:order_id>", methods=["POST"])
@login_required("admin")
def update_status(order_id):
    status = request.form.get("status")
    if status in ["Received", "Preparing", "Ready", "Delivered", "Cancelled"]:
        with db() as con:
            con.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
    return redirect(url_for("admin"))

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
