import json
import os
import sqlite3
import uuid
from functools import wraps

from flask import (
    Flask,
    abort,
    g,
    jsonify,
    redirect,
    render_template,
    render_template_string,
    request,
    send_from_directory,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IS_VERCEL = bool(os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"))
STATIC_DIR = os.path.join(BASE_DIR, "public", "static")
TMP_UPLOAD_DIR = "/tmp/getgoods_uploads"
DB_PATH = "/tmp/getgoods.db" if IS_VERCEL else os.path.join(BASE_DIR, "getgoods.db")
UPLOAD_DIR = TMP_UPLOAD_DIR if IS_VERCEL else os.path.join(STATIC_DIR, "uploads")

os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(
    __name__,
    template_folder="templates",
    static_folder="public/static",
    static_url_path="/static",
)
app.secret_key = os.environ.get("GETGOODS_SECRET_KEY", "getgoods-local-dev-secret-key")
app.config["MAX_CONTENT_LENGTH"] = 4 * 1024 * 1024  # 4 MB upload limit (Vercel safe)


# ---------------------------------------------------------------------------
# Template Filters
# ---------------------------------------------------------------------------
@app.template_filter("currency_format")
def currency_format(value):
    try:
        return f"{float(value):,.2f}"
    except (TypeError, ValueError):
        return "0.00"


# ---------------------------------------------------------------------------
# Database Helpers
# ---------------------------------------------------------------------------
def get_db():
    if not os.path.exists(DB_PATH):
        init_db()
    if "db" not in g:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        g.db = conn
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'buyer',
            phone_number TEXT NOT NULL DEFAULT '',
            date_of_birth TEXT NOT NULL DEFAULT '',
            address TEXT NOT NULL DEFAULT '',
            gender TEXT NOT NULL DEFAULT 'Other',
            profile_picture TEXT NOT NULL DEFAULT 'images/Bossing2.jpg',
            shop_name TEXT NOT NULL DEFAULT '',
            shop_description TEXT NOT NULL DEFAULT '',
            shop_rating TEXT NOT NULL DEFAULT '4.9 / 5.0'
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seller_id INTEGER,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT NOT NULL,
            stock INTEGER NOT NULL DEFAULT 0,
            image_path TEXT NOT NULL,
            seller_name TEXT NOT NULL DEFAULT 'GetGoods Official Store',
            seller_contact TEXT NOT NULL DEFAULT '0917-555-0199',
            seller_rating TEXT NOT NULL DEFAULT '4.9 ★',
            seller_description TEXT NOT NULL DEFAULT 'Verified local seller offering genuine gadgets and everyday essentials.'
        );

        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            UNIQUE(user_id, product_id)
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            payment_method TEXT NOT NULL DEFAULT 'Cash on Delivery',
            delivery_address TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'To Ship',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            product_price REAL NOT NULL,
            quantity INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS seller_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            shop_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone_number TEXT NOT NULL,
            business_type TEXT NOT NULL,
            pickup_address TEXT NOT NULL,
            bir_cert TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
    )

    # Seed users if empty
    user_count = cur.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count == 0:
        cur.execute(
            """
            INSERT INTO users (
                name, email, password_hash, role, phone_number,
                date_of_birth, address, gender, profile_picture,
                shop_name, shop_description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Kean",
                "demo@getgoods.com",
                generate_password_hash("password123"),
                "seller",
                "09171234567",
                "2002-05-15",
                "123 Rizal Ave, Manila, Metro Manila",
                "Male",
                "images/Bossing2.jpg",
                "GetGoods Official Store",
                "Authorized local distributor for phones, laptops, gadgets, and accessories.",
            ),
        )
        demo_user_id = cur.lastrowid

        cur.execute(
            """
            INSERT INTO users (
                name, email, password_hash, role, phone_number,
                date_of_birth, address, gender, profile_picture
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "Admin",
                "admin@getgoods.com",
                generate_password_hash("admin123"),
                "admin",
                "09180000001",
                "1998-01-01",
                "GetGoods HQ, Makati City",
                "Other",
                "images/Bossing2.jpg",
            ),
        )

        cur.execute(
            "INSERT INTO notifications (user_id, message) VALUES (?, ?)",
            (
                demo_user_id,
                "Welcome to GetGoods! Explore deals across all categories.",
            ),
        )

    # Seed products if empty
    product_count = cur.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if product_count == 0:
        demo_seller = cur.execute(
            "SELECT id FROM users WHERE email = ?", ("demo@getgoods.com",)
        ).fetchone()
        seller_id = demo_seller["id"] if demo_seller else 1

        sample_products = [
            (
                seller_id,
                "iPhone 15 Pro",
                "Titanium design with A17 Pro chip, 48MP main camera system, and USB-C connectivity.",
                64990.00,
                "mobile_phones",
                15,
                "uploads/iphone15pro.png",
                "GetGoods Official Store",
                "0917-555-0199",
                "4.9 ★",
                "Authorized distributor for flagship smartphones and accessories.",
            ),
            (
                seller_id,
                "POCO F6 Pro 5G",
                "Snapdragon 8 Gen 2 powerhouse with WQHD+ 120Hz Flow AMOLED display and 120W HyperCharge.",
                26999.00,
                "mobile_phones",
                24,
                "uploads/pocof6pro.png",
                "POCO Flagship PH",
                "0917-555-0122",
                "4.9 ★",
                "Official POCO partner offering local warranty and fast dispatch.",
            ),
            (
                seller_id,
                "POCO F6 5G",
                "Snapdragon 8s Gen 3 processor, CrystalRes 120Hz AMOLED screen, and 90W turbo charging.",
                19999.00,
                "mobile_phones",
                30,
                "uploads/pocof6.png",
                "POCO Flagship PH",
                "0917-555-0122",
                "4.9 ★",
                "Official POCO partner offering local warranty and fast dispatch.",
            ),
            (
                seller_id,
                "POCO X6 Pro 5G",
                "Dimensity 8300-Ultra gaming smartphone with 64MP OIS triple camera and 67W turbo charging.",
                16999.00,
                "mobile_phones",
                18,
                "uploads/pocox6pro.jpg",
                "POCO Flagship PH",
                "0917-555-0122",
                "4.8 ★",
                "Official POCO partner offering local warranty and fast dispatch.",
            ),
            (
                seller_id,
                'POCO Pad 12.1" Tablet',
                "Large 12.1-inch 2.5K 120Hz display with quad Dolby Atmos speakers and 10,000mAh battery.",
                14999.00,
                "gadgets",
                20,
                "uploads/pocopad.jpg",
                "GetGoods Official Store",
                "0917-555-0199",
                "4.9 ★",
                "Authorized distributor for tablets, wearables, and smart gadgets.",
            ),
            (
                seller_id,
                "ProBook Slim 15 Laptop",
                "Lightweight 15.6-inch Full HD laptop with 16GB RAM, 512GB NVMe SSD, and all-day battery.",
                42500.00,
                "laptops",
                10,
                "images/laptop.jpg",
                "Manila Tech Hub",
                "0918-222-4455",
                "4.8 ★",
                "Work and gaming laptops with 2-year local service coverage.",
            ),
            (
                seller_id,
                "Smart Fitness Watch Series 9",
                "AMOLED always-on smartwatch with GPS tracking, heart-rate monitor, and 7-day battery.",
                5499.00,
                "accessories",
                35,
                "images/watch.png",
                "GetGoods Official Store",
                "0917-555-0199",
                "4.9 ★",
                "Genuine tech accessories and everyday wearables.",
            ),
            (
                seller_id,
                "Studio Wireless ANC Headphones",
                "Active noise-canceling over-ear headphones with 40-hour playback and rich studio bass.",
                4299.00,
                "audio",
                28,
                "images/audio.png",
                "SoundCraft PH",
                "0917-888-3344",
                "4.9 ★",
                "Premium personal audio gear tested by musicians and audiophiles.",
            ),
            (
                seller_id,
                "Pro Wireless Gaming Controller",
                "Low-latency dual-mode wireless controller with Hall-effect triggers and ergonomic grip.",
                3199.00,
                "gaming",
                40,
                "images/gaming.png",
                "PixelArena Store",
                "0919-444-7788",
                "4.8 ★",
                "Esports peripherals and console accessories.",
            ),
            (
                seller_id,
                '55" 4K Ultra HD Smart TV',
                "Bezel-less 4K HDR smart television with built-in streaming apps and Dolby Audio.",
                24990.00,
                "home_entertainment",
                8,
                "images/tv.png",
                "HomeVision Appliances",
                "0917-666-9900",
                "4.7 ★",
                "Home cinema displays and living room electronics.",
            ),
            (
                seller_id,
                "Everyday Pantry Essentials Bundle",
                "Curated household grocery bundle including snacks, beverages, and cooking staples.",
                1250.00,
                "groceries",
                50,
                "images/groceries.png",
                "FreshMart Express",
                "0917-333-1122",
                "4.9 ★",
                "Same-day packed pantry staples and household supplies.",
            ),
        ]

        cur.executemany(
            """
            INSERT INTO products (
                seller_id, name, description, price, category, stock,
                image_path, seller_name, seller_contact, seller_rating, seller_description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            sample_products,
        )

    # Seed one sample pending seller request if empty
    req_count = cur.execute("SELECT COUNT(*) FROM seller_requests").fetchone()[0]
    if req_count == 0:
        cur.execute(
            """
            INSERT INTO seller_requests (
                user_id, shop_name, email, phone_number, business_type, pickup_address, bir_cert, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending')
            """,
            (
                1,
                "TechHub Manila",
                "techhub@example.com",
                "09179876543",
                "sole_proprietorship",
                "45 Ayala Ave, Makati City",
                "/static/uploads/GGs_Logo.png",
            ),
        )

    conn.commit()
    conn.close()


def get_current_user():
    """Return the logged-in user row, or fall back to the seeded demo account."""
    db = get_db()
    user_id = session.get("user_id")
    if user_id:
        row = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        if row:
            return dict(row)

    # Fallback to seeded demo account so browsing works out of the box
    row = db.execute("SELECT * FROM users WHERE email = ?", ("demo@getgoods.com",)).fetchone()
    if row is None:
        row = db.execute("SELECT * FROM users ORDER BY id ASC LIMIT 1").fetchone()
    if row:
        session["user_id"] = row["id"]
        session["user_name"] = row["name"]
        session["role"] = row["role"]
        return dict(row)
    return None


def save_uploaded_file(file_storage, prefix="upload"):
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    if not filename:
        return None
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    unique_name = f"{prefix}_{uuid.uuid4().hex[:8]}_{filename}"
    dest = os.path.join(UPLOAD_DIR, unique_name)
    file_storage.save(dest)
    if IS_VERCEL:
        return f"tmp_uploads/{unique_name}"
    return f"uploads/{unique_name}"


def resolve_asset_response(rel_path, default_rel_path):
    rel_path = (rel_path or default_rel_path).lstrip("/")
    if rel_path.startswith("static/"):
        rel_path = rel_path[len("static/") :]
    if rel_path.startswith("tmp_uploads/"):
        filename = rel_path[len("tmp_uploads/") :]
        if os.path.isfile(os.path.join(TMP_UPLOAD_DIR, filename)):
            return send_from_directory(TMP_UPLOAD_DIR, filename)
        return redirect(f"/static/{default_rel_path}", code=302)
    if not IS_VERCEL and not os.path.isfile(os.path.join(STATIC_DIR, rel_path)):
        rel_path = default_rel_path
    return redirect(f"/static/{rel_path}", code=302)


@app.route("/favicon.ico")
def favicon():
    return redirect("/static/images/GGs_logo_icon.png", code=307)


@app.route("/tmp-uploads/<path:filename>")
def serve_tmp_upload(filename):
    return send_from_directory(TMP_UPLOAD_DIR, filename)


# ---------------------------------------------------------------------------
# Auth & Landing Routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/submit_form", methods=["POST"])
def submit_form():
    name = (request.form.get("name") or "").strip()
    email = (request.form.get("email") or "").strip().lower()
    password = request.form.get("password") or ""

    if not name or not email or not password:
        return redirect(url_for("index"))

    db = get_db()
    existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        db.execute(
            "UPDATE users SET name = ?, password_hash = ? WHERE id = ?",
            (name, generate_password_hash(password), existing["id"]),
        )
        user_id = existing["id"]
    else:
        cur = db.execute(
            """
            INSERT INTO users (name, email, password_hash, role)
            VALUES (?, ?, ?, 'buyer')
            """,
            (name, email, generate_password_hash(password)),
        )
        user_id = cur.lastrowid
        db.execute(
            "INSERT INTO notifications (user_id, message) VALUES (?, ?)",
            (user_id, f"Welcome to GetGoods, {name}!"),
        )
    db.commit()

    return render_template("success.html", name=name)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            session["role"] = user["role"]
            if user["role"] == "admin":
                return redirect(url_for("admin_dashboard"))
            return redirect(url_for("home"))
        return (
            render_template_string(
                """
                <!DOCTYPE html>
                <html lang="en">
                <head>
                  <meta charset="UTF-8" />
                  <title>Login Failed - GetGoods</title>
                  <link rel="stylesheet" href="/static/style.css" />
                </head>
                <body>
                  <div class="wrapper" style="text-align:center;">
                    <h1>Invalid Credentials</h1>
                    <p style="margin:16px 0; color:#fff;">
                      Email or password did not match.<br/>
                      Demo buyer/seller: <b>demo@getgoods.com</b> / <b>password123</b><br/>
                      Demo admin: <b>admin@getgoods.com</b> / <b>admin123</b>
                    </p>
                    <a href="/login" class="btn" style="display:inline-block; line-height:45px; text-decoration:none; text-align:center;">Back to Login</a>
                  </div>
                </body>
                </html>
                """
            ),
            401,
        )
    return render_template("login.html")


@app.route("/login/google")
def login_google():
    """Local dev shortcut: sign in as the seeded demo account."""
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE email = ?", ("demo@getgoods.com",)).fetchone()
    if user:
        session["user_id"] = user["id"]
        session["user_name"] = user["name"]
        session["role"] = user["role"]
    return redirect(url_for("home"))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/privacy-policy.html")
def privacy_policy():
    return render_template_string(
        """
        <!DOCTYPE html>
        <html lang="en">
        <head><meta charset="UTF-8"><title>Privacy Policy - GetGoods</title></head>
        <body style="font-family:sans-serif; max-width:720px; margin:40px auto; padding:0 20px;">
          <h1>GetGoods Privacy Policy</h1>
          <p>This is a local development instance of GetGoods. All account and order data is stored locally in SQLite.</p>
          <p><a href="/">Back to Sign Up</a> | <a href="/home">Go to Store</a></p>
        </body>
        </html>
        """
    )


# ---------------------------------------------------------------------------
# Buyer Storefront & Product Details
# ---------------------------------------------------------------------------
@app.route("/home")
def home():
    user = get_current_user()
    db = get_db()
    products = [
        dict(row)
        for row in db.execute("SELECT * FROM products ORDER BY id ASC").fetchall()
    ]
    notifications = [
        dict(row)
        for row in db.execute(
            "SELECT message FROM notifications WHERE user_id = ? ORDER BY id DESC LIMIT 10",
            (user["id"],),
        ).fetchall()
    ]
    return render_template(
        "buyer.html",
        user=user["name"],
        products=products,
        notifications=notifications,
    )


@app.route("/image/<int:product_id>")
def get_image(product_id):
    db = get_db()
    row = db.execute("SELECT image_path FROM products WHERE id = ?", (product_id,)).fetchone()
    rel_path = row["image_path"] if row and row["image_path"] else "images/GGs_logo_icon.png"
    return resolve_asset_response(rel_path, "images/GGs_logo_icon.png")


@app.route("/product/<int:product_id>")
def product_details(product_id):
    user = get_current_user()
    db = get_db()
    row = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if row is None:
        abort(404)
    return render_template(
        "product_details.html",
        user=user["name"],
        product=dict(row),
    )


# ---------------------------------------------------------------------------
# Cart & Checkout
# ---------------------------------------------------------------------------
@app.route("/add-to-cart", methods=["POST"])
def add_to_cart():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    quantity = int(data.get("quantity", 1))

    if not product_id or quantity < 1:
        return jsonify({"success": False, "error": "Invalid product or quantity"}), 400

    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (int(product_id),)).fetchone()
    if not product:
        return jsonify({"success": False, "error": "Product not found"}), 404
    if product["stock"] < quantity:
        return jsonify({"success": False, "error": "Insufficient stock"}), 400

    existing = db.execute(
        "SELECT id, quantity FROM cart_items WHERE user_id = ? AND product_id = ?",
        (user["id"], product["id"]),
    ).fetchone()
    if existing:
        new_qty = min(product["stock"], existing["quantity"] + quantity)
        db.execute("UPDATE cart_items SET quantity = ? WHERE id = ?", (new_qty, existing["id"]))
    else:
        db.execute(
            "INSERT INTO cart_items (user_id, product_id, quantity) VALUES (?, ?, ?)",
            (user["id"], product["id"], quantity),
        )
    db.commit()
    return jsonify({"success": True, "message": "Product added to cart successfully!"})


@app.route("/cart")
def cart():
    user = get_current_user()
    db = get_db()
    rows = db.execute(
        """
        SELECT
            c.id AS cart_item_id,
            c.product_id,
            c.quantity,
            p.name,
            p.description,
            p.price
        FROM cart_items c
        JOIN products p ON p.id = c.product_id
        WHERE c.user_id = ?
        ORDER BY c.id DESC
        """,
        (user["id"],),
    ).fetchall()
    cart_items = [dict(row) for row in rows]
    return render_template("cart.html", user=user["name"], cart_items=cart_items)


@app.route("/update-cart-item/<int:cart_item_id>", methods=["POST"])
def update_cart_item(cart_item_id):
    user = get_current_user()
    qty = request.form.get("quantity")
    if qty is None and request.is_json:
        qty = (request.get_json(silent=True) or {}).get("quantity")
    try:
        qty = max(1, int(qty))
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Invalid quantity"}), 400

    db = get_db()
    db.execute(
        "UPDATE cart_items SET quantity = ? WHERE id = ? AND user_id = ?",
        (qty, cart_item_id, user["id"]),
    )
    db.commit()
    return jsonify({"success": True})


@app.route("/remove-from-cart/<int:cart_item_id>", methods=["POST", "DELETE"])
def remove_from_cart(cart_item_id):
    user = get_current_user()
    db = get_db()
    db.execute(
        "DELETE FROM cart_items WHERE id = ? AND user_id = ?",
        (cart_item_id, user["id"]),
    )
    db.commit()
    return jsonify({"success": True})


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    user = get_current_user()
    db = get_db()

    if request.method == "POST":
        product_id = request.form.get("product_id")
        selected_items_raw = request.form.get("selected_items")

        # Case 1: Buy Now from product_details.html
        if product_id:
            qty = max(1, int(request.form.get("quantity", 1)))
            product = db.execute(
                "SELECT * FROM products WHERE id = ?", (int(product_id),)
            ).fetchone()
            if not product:
                return redirect(url_for("home"))
            items = [
                {
                    "cart_item_id": None,
                    "product_id": product["id"],
                    "product_name": product["name"],
                    "product_price": float(product["price"]),
                    "quantity": qty,
                }
            ]
            session["checkout_items"] = items
            cart_total = sum(i["product_price"] * i["quantity"] for i in items)
            user_address = {"address": user["address"]} if user.get("address") else None
            return render_template(
                "checkout.html",
                user=user["name"],
                user_address=user_address,
                cart_items=items,
                cart_total=cart_total,
            )

        # Case 2: Check Out selected items from cart.html
        if selected_items_raw and selected_items_raw.strip():
            try:
                selected = json.loads(selected_items_raw)
            except json.JSONDecodeError:
                selected = []
            items = []
            for entry in selected:
                cid = entry.get("cart_item_id")
                qty = max(1, int(entry.get("quantity", 1)))
                row = db.execute(
                    """
                    SELECT c.id AS cart_item_id, p.id AS product_id, p.name, p.price
                    FROM cart_items c
                    JOIN products p ON p.id = c.product_id
                    WHERE c.id = ? AND c.user_id = ?
                    """,
                    (int(cid), user["id"]),
                ).fetchone()
                if row:
                    items.append(
                        {
                            "cart_item_id": row["cart_item_id"],
                            "product_id": row["product_id"],
                            "product_name": row["name"],
                            "product_price": float(row["price"]),
                            "quantity": qty,
                        }
                    )
            if items:
                session["checkout_items"] = items
                cart_total = sum(i["product_price"] * i["quantity"] for i in items)
                user_address = {"address": user["address"]} if user.get("address") else None
                return render_template(
                    "checkout.html",
                    user=user["name"],
                    user_address=user_address,
                    cart_items=items,
                    cart_total=cart_total,
                )

        # Case 3: Place Order submission from checkout.html
        pending_items = session.get("checkout_items") or []
        if pending_items:
            total_amount = sum(i["product_price"] * i["quantity"] for i in pending_items)
            cur = db.execute(
                """
                INSERT INTO orders (user_id, total_amount, payment_method, delivery_address, status)
                VALUES (?, ?, ?, ?, 'To Ship')
                """,
                (
                    user["id"],
                    total_amount,
                    request.form.get("payment_method") or "Cash on Delivery",
                    user.get("address") or "Default Address",
                ),
            )
            order_id = cur.lastrowid
            for item in pending_items:
                db.execute(
                    """
                    INSERT INTO order_items (order_id, product_id, product_name, product_price, quantity)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        order_id,
                        item["product_id"],
                        item["product_name"],
                        item["product_price"],
                        item["quantity"],
                    ),
                )
                db.execute(
                    "UPDATE products SET stock = MAX(0, stock - ?) WHERE id = ?",
                    (item["quantity"], item["product_id"]),
                )
                if item.get("cart_item_id"):
                    db.execute(
                        "DELETE FROM cart_items WHERE id = ? AND user_id = ?",
                        (item["cart_item_id"], user["id"]),
                    )
            db.execute(
                "INSERT INTO notifications (user_id, message) VALUES (?, ?)",
                (
                    user["id"],
                    f"Order #{order_id} placed successfully (₱{total_amount:,.2f}).",
                ),
            )
            db.commit()
            session.pop("checkout_items", None)
            return redirect(url_for("my_purchases"))

    # GET /checkout: show pending items or current cart items
    items = session.get("checkout_items")
    if not items:
        rows = db.execute(
            """
            SELECT c.id AS cart_item_id, p.id AS product_id, p.name AS product_name,
                   p.price AS product_price, c.quantity
            FROM cart_items c
            JOIN products p ON p.id = c.product_id
            WHERE c.user_id = ?
            """,
            (user["id"],),
        ).fetchall()
        items = [dict(row) for row in rows]
        session["checkout_items"] = items

    cart_total = sum(float(i["product_price"]) * int(i["quantity"]) for i in items)
    user_address = {"address": user["address"]} if user.get("address") else None
    return render_template(
        "checkout.html",
        user=user["name"],
        user_address=user_address,
        cart_items=items,
        cart_total=cart_total,
    )


@app.route("/api/cart-items")
def api_cart_items():
    user = get_current_user()
    db = get_db()
    rows = db.execute(
        """
        SELECT p.name, p.price, c.quantity
        FROM cart_items c
        JOIN products p ON p.id = c.product_id
        WHERE c.user_id = ?
        """,
        (user["id"],),
    ).fetchall()
    return jsonify({"cartItems": [dict(r) for r in rows]})


@app.route("/api/confirm-order", methods=["POST"])
def api_confirm_order():
    user = get_current_user()
    data = request.get_json(silent=True) or {}
    address = ", ".join(
        part
        for part in [data.get("address"), data.get("city"), data.get("postalCode")]
        if part
    )
    db = get_db()
    rows = db.execute(
        """
        SELECT c.id AS cart_item_id, p.id AS product_id, p.name, p.price, c.quantity
        FROM cart_items c
        JOIN products p ON p.id = c.product_id
        WHERE c.user_id = ?
        """,
        (user["id"],),
    ).fetchall()
    total_amount = sum(r["price"] * r["quantity"] for r in rows)
    cur = db.execute(
        """
        INSERT INTO orders (user_id, total_amount, payment_method, delivery_address, status)
        VALUES (?, ?, 'Cash on Delivery', ?, 'To Ship')
        """,
        (user["id"], total_amount, address or user.get("address") or ""),
    )
    order_id = cur.lastrowid
    for r in rows:
        db.execute(
            """
            INSERT INTO order_items (order_id, product_id, product_name, product_price, quantity)
            VALUES (?, ?, ?, ?, ?)
            """,
            (order_id, r["product_id"], r["name"], r["price"], r["quantity"]),
        )
    db.execute("DELETE FROM cart_items WHERE user_id = ?", (user["id"],))
    db.commit()
    return jsonify({"success": True, "order_id": order_id})


# ---------------------------------------------------------------------------
# User Account & Purchases
# ---------------------------------------------------------------------------
@app.route("/my-account")
def my_account():
    user = get_current_user()
    return render_template("user-profile.html", user=user, user_id=user["id"])


@app.route("/get-profile-picture/<int:user_id>")
def get_profile_picture(user_id):
    db = get_db()
    row = db.execute("SELECT profile_picture FROM users WHERE id = ?", (user_id,)).fetchone()
    rel_path = row["profile_picture"] if row and row["profile_picture"] else "images/Bossing2.jpg"
    return resolve_asset_response(rel_path, "images/Bossing2.jpg")


@app.route("/update-account", methods=["POST"])
def update_account():
    user = get_current_user()
    name = (request.form.get("name") or user["name"]).strip()
    email = (request.form.get("email") or user["email"]).strip().lower()
    phone_number = (request.form.get("phone_number") or "").strip()
    date_of_birth = (request.form.get("date_of_birth") or "").strip()
    address = (request.form.get("address") or "").strip()
    gender = (request.form.get("gender") or "Other").strip()

    profile_pic = user.get("profile_picture") or "images/Bossing2.jpg"
    uploaded = save_uploaded_file(request.files.get("profile_picture"), prefix=f"avatar_{user['id']}")
    if uploaded:
        profile_pic = uploaded

    db = get_db()
    try:
        db.execute(
            """
            UPDATE users
            SET name = ?, email = ?, phone_number = ?, date_of_birth = ?,
                address = ?, gender = ?, profile_picture = ?
            WHERE id = ?
            """,
            (name, email, phone_number, date_of_birth, address, gender, profile_pic, user["id"]),
        )
        db.commit()
        session["user_name"] = name
        return jsonify({"success": True})
    except sqlite3.IntegrityError:
        return jsonify({"success": False, "message": "Email is already in use."}), 400


@app.route("/update-profile-picture", methods=["POST"])
def update_profile_picture():
    user = get_current_user()
    uploaded = save_uploaded_file(request.files.get("profile_picture"), prefix=f"avatar_{user['id']}")
    if not uploaded:
        return jsonify({"success": False, "message": "No image uploaded."}), 400
    db = get_db()
    db.execute("UPDATE users SET profile_picture = ? WHERE id = ?", (uploaded, user["id"]))
    db.commit()
    return jsonify({"success": True})


@app.route("/my-purchases")
def my_purchases():
    user = get_current_user()
    db = get_db()
    orders = [
        dict(row)
        for row in db.execute(
            "SELECT * FROM orders WHERE user_id = ? ORDER BY id DESC", (user["id"],)
        ).fetchall()
    ]
    for order in orders:
        order["items"] = [
            dict(item)
            for item in db.execute(
                "SELECT * FROM order_items WHERE order_id = ?", (order["id"],)
            ).fetchall()
        ]
    return render_template_string(
        """
        <!DOCTYPE html>
        <html lang="en">
        <head>
          <meta charset="UTF-8" />
          <meta name="viewport" content="width=device-width, initial-scale=1.0" />
          <title>My Purchases - GetGoods</title>
          <link rel="stylesheet" href="/static/buyerstyle.css" />
          <link rel="stylesheet" href="https://unpkg.com/boxicons@2.1.4/css/boxicons.min.css" />
        </head>
        <body>
          <div class="navbar">
            <div class="navbar-top">
              <div class="navbar-links">
                <a href="/seller-centre">Seller Centre</a>
                <a href="/start-sell">Start Selling</a>
              </div>
              <div class="navbar-right">
                <div class="dropdown">
                  <a href="#"><i class="bx bx-user"></i> {{ user }}</a>
                  <div class="dropdown-content">
                    <a href="/my-account">My Account</a>
                    <a href="/my-purchases">My Purchases</a>
                    <a href="/logout">Logout</a>
                  </div>
                </div>
              </div>
            </div>
            <div class="navbar-bottom">
              <a href="/home" class="logo">
                <img src="/static/images/GGs_logo_icon.png" alt="Logo" class="logo-img" />
                GetGoods Purchases
              </a>
              <div class="icon-container">
                <a href="/cart"><i class="bx bx-cart"></i></a>
              </div>
            </div>
          </div>
          <div style="max-width:900px; margin:30px auto; padding:20px; background:#fff; border-radius:10px; box-shadow:0 2px 8px rgba(0,0,0,0.08);">
            <h2 style="margin-bottom:20px;">My Purchases</h2>
            {% if orders %}
              {% for order in orders %}
              <div style="border:1px solid #e5e7eb; border-radius:8px; padding:16px; margin-bottom:16px;">
                <div style="display:flex; justify-content:space-between; margin-bottom:10px;">
                  <strong>Order #{{ order.id }}</strong>
                  <span style="color:#d97706; font-weight:600;">{{ order.status }}</span>
                </div>
                <p style="font-size:14px; color:#555; margin-bottom:8px;">
                  Payment: {{ order.payment_method }} | Address: {{ order.delivery_address }}
                </p>
                {% for item in order["items"] %}
                <div style="display:flex; justify-content:space-between; padding:4px 0;">
                  <span>{{ item.product_name }} (x{{ item.quantity }})</span>
                  <span>₱{{ item.product_price | currency_format }}</span>
                </div>
                {% endfor %}
                <hr style="margin:10px 0; border:none; border-top:1px solid #eee;" />
                <div style="text-align:right; font-weight:700;">
                  Total: ₱{{ order.total_amount | currency_format }}
                </div>
              </div>
              {% endfor %}
            {% else %}
              <p>You have no orders yet. <a href="/home" style="color:#007bff;">Start shopping!</a></p>
            {% endif %}
          </div>
        </body>
        </html>
        """,
        user=user["name"],
        orders=orders,
    )


# ---------------------------------------------------------------------------
# Seller Centre & Product Management
# ---------------------------------------------------------------------------
@app.route("/seller-centre")
@app.route("/dashboard")
def seller_centre():
    user = get_current_user()
    return render_template("dashboard.html", user=user["name"])


@app.route("/start-sell")
def start_sell():
    user = get_current_user()
    return render_template("seller-register.html", user=user["name"])


@app.route("/start-register")
def start_register():
    return render_template("seller-input-reg.html")


@app.route("/submit_seller_info", methods=["POST"])
def submit_seller_info():
    user = get_current_user()
    shop_name = (request.form.get("shop_name") or "").strip()
    pickup_address = (request.form.get("pickup_address") or "").strip()
    email = (request.form.get("email") or "").strip()
    phone_number = (request.form.get("phone_number") or "").strip()
    business_type = (request.form.get("business_type") or "sole_proprietorship").strip()

    uploaded = save_uploaded_file(request.files.get("bir_cert"), prefix="bir_cert")
    if uploaded and uploaded.startswith("tmp_uploads/"):
        bir_cert_url = f"/tmp-uploads/{uploaded[len('tmp_uploads/'):]}"
    elif uploaded:
        bir_cert_url = f"/static/{uploaded}"
    else:
        bir_cert_url = "/static/uploads/GGs_Logo.png"

    db = get_db()
    db.execute(
        """
        INSERT INTO seller_requests (
            user_id, shop_name, email, phone_number, business_type, pickup_address, bir_cert, status
        ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending')
        """,
        (user["id"], shop_name, email, phone_number, business_type, pickup_address, bir_cert_url),
    )
    db.commit()
    return render_template("seller-submit.html", user=user["name"])


@app.route("/products")
def products_list():
    db = get_db()
    products = [
        dict(row)
        for row in db.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
    ]
    return render_template("products.html", products=products)


@app.route("/add-product", methods=["GET", "POST"])
def add_product():
    if request.method == "POST":
        user = get_current_user()
        name = (request.form.get("product_name") or "").strip()
        description = (request.form.get("product_description") or "").strip()
        price_raw = (request.form.get("product_price") or "0").replace(",", "").strip()
        category = (request.form.get("category") or "gadgets").strip()
        stock = max(0, int(request.form.get("product_stock") or 0))
        try:
            price = float(price_raw)
        except ValueError:
            price = 0.0

        uploaded = save_uploaded_file(request.files.get("product_image"), prefix="product")
        image_path = uploaded or "images/GGs_logo_icon.png"

        db = get_db()
        db.execute(
            """
            INSERT INTO products (
                seller_id, name, description, price, category, stock,
                image_path, seller_name, seller_contact, seller_rating, seller_description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, '4.9 ★', ?)
            """,
            (
                user["id"],
                name,
                description,
                price,
                category,
                stock,
                image_path,
                user.get("shop_name") or f"{user['name']}'s Shop",
                user.get("phone_number") or "0917-555-0199",
                user.get("shop_description") or "Verified GetGoods seller.",
            ),
        )
        db.commit()
        return redirect(url_for("products_list"))

    return render_template("add-product.html")


@app.route("/update-stock/<int:product_id>", methods=["POST"])
def update_stock(product_id):
    data = request.get_json(silent=True) or {}
    try:
        new_stock = max(0, int(data.get("new_stock", 0)))
    except (TypeError, ValueError):
        return jsonify({"success": False, "error": "Invalid stock value"}), 400

    db = get_db()
    db.execute("UPDATE products SET stock = ? WHERE id = ?", (new_stock, product_id))
    db.commit()
    return jsonify({"success": True, "new_stock": new_stock})


@app.route("/remove-product/<int:product_id>", methods=["DELETE", "POST"])
def remove_product(product_id):
    db = get_db()
    db.execute("DELETE FROM cart_items WHERE product_id = ?", (product_id,))
    db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()
    return jsonify({"success": True})


@app.route("/update-product/<int:product_id>", methods=["POST"])
def update_product(product_id):
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    description = (data.get("description") or "").strip()
    price_raw = str(data.get("price", "0")).replace(",", "").strip()
    try:
        price = float(price_raw)
    except ValueError:
        return jsonify({"success": False, "error": "Invalid price"}), 400

    db = get_db()
    db.execute(
        "UPDATE products SET name = ?, description = ?, price = ? WHERE id = ?",
        (name, description, price, product_id),
    )
    db.commit()
    return jsonify({"success": True})


# ---------------------------------------------------------------------------
# Admin Dashboard & Seller Requests
# ---------------------------------------------------------------------------
@app.route("/admin-dashboard")
def admin_dashboard():
    return render_template("admin_dashboard.html")


@app.route("/seller-requests")
def seller_requests():
    db = get_db()
    reqs = [
        dict(row)
        for row in db.execute(
            "SELECT * FROM seller_requests WHERE status = 'pending' ORDER BY id DESC"
        ).fetchall()
    ]
    return render_template("seller_requests.html", requests=reqs)


@app.route("/approve_seller/<int:request_id>", methods=["POST"])
def approve_seller(request_id):
    db = get_db()
    req = db.execute("SELECT * FROM seller_requests WHERE id = ?", (request_id,)).fetchone()
    if not req:
        if request.is_json:
            return jsonify({"status": "error", "message": "Request not found"}), 404
        return redirect(url_for("seller_requests"))

    db.execute("UPDATE seller_requests SET status = 'approved' WHERE id = ?", (request_id,))
    if req["user_id"]:
        db.execute(
            "UPDATE users SET role = 'seller', shop_name = ? WHERE id = ?",
            (req["shop_name"], req["user_id"]),
        )
        db.execute(
            "INSERT INTO notifications (user_id, message) VALUES (?, ?)",
            (req["user_id"], f"Your seller application for {req['shop_name']} was approved!"),
        )
    db.commit()

    if request.is_json:
        return jsonify({"status": "approved", "message": "Seller Approved"})
    return redirect(url_for("seller_requests"))


@app.route("/reject_seller/<int:request_id>", methods=["POST"])
def reject_seller(request_id):
    db = get_db()
    req = db.execute("SELECT * FROM seller_requests WHERE id = ?", (request_id,)).fetchone()
    if not req:
        if request.is_json:
            return jsonify({"status": "error", "message": "Request not found"}), 404
        return redirect(url_for("seller_requests"))

    db.execute("UPDATE seller_requests SET status = 'rejected' WHERE id = ?", (request_id,))
    if req["user_id"]:
        db.execute(
            "INSERT INTO notifications (user_id, message) VALUES (?, ?)",
            (req["user_id"], f"Your seller application for {req['shop_name']} was rejected."),
        )
    db.commit()

    if request.is_json:
        return jsonify({"status": "rejected", "message": "Seller Denied"})
    return redirect(url_for("seller_requests"))


# Initialize SQLite database at import time (required for Vercel serverless)
init_db()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)
