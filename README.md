# GetGoods

**GetGoods** is a multi-role e-commerce marketplace web application built with **Python (Flask)**, **Jinja2**, and **SQLite**, featuring buyer shopping flows, a seller centre for inventory management, and an admin panel for reviewing seller applications.

**Live Demo:** https://getgoods-web.vercel.app  
**Storefront:** https://getgoods-web.vercel.app/home

---

## Features

### Buyer Experience
- **Authentication:** Account registration with password validation and Terms of Service modal (`/`), login (`/login`), one-click demo sign-in (`/login/google`), and logout (`/logout`).
- **Storefront (`/home`):** Dual promotional slideshows, 8 category filters (*Gadgets, Accessories, Mobile Phones, Laptops, Home Entertainment, Groceries, Audio, Gaming*), live keyword search, price sorting (highest/lowest), and user notifications.
- **Product Details (`/product/<id>`):** Full item details, live stock availability, quantity selector, **Add to Cart**, **Buy Now**, and verified seller info.
- **Shopping Cart & Checkout (`/cart`, `/checkout`, `/my-purchases`):** Select individual or all items, update quantities, remove items, review delivery address and payment options, place orders with automatic stock deduction, and view order history.
- **User Profile (`/my-account`):** Edit name, email, phone number, date of birth, address, gender, and upload a profile picture.

### Seller Centre
- **Seller Onboarding (`/start-sell`, `/start-register`):** Submit shop name, pickup address, contact info, business type, and BIR certificate for admin review.
- **Seller Dashboard (`/seller-centre`, `/dashboard`):** Sales overview, recent orders, analytics cards, and light/dark theme toggle.
- **Inventory Management (`/products`, `/add-product`):** Add new products with pricing, category, stock, and image upload; adjust stock inline or remove listings.

### Admin Panel
- **Admin Dashboard (`/admin-dashboard`):** Platform metrics, recent orders, updates, reminders, and dark mode toggle.
- **Seller Requests (`/seller-requests`):** Inspect submitted seller applications and approve or reject them, automatically upgrading approved accounts and sending user notifications.

---

## Tech Stack

- **Backend:** Python 3, Flask 3.1, Werkzeug
- **Database:** SQLite (`sqlite3`)
- **Frontend:** HTML5, Jinja2, CSS3, Vanilla JavaScript, jQuery
- **Icons & Fonts:** Google Material Icons, Boxicons, Poppins
- **Hosting:** Vercel (Python Fluid Compute + Edge CDN for `public/static`)

---

## Demo Accounts

The database automatically seeds sample accounts, 11 products across all 8 categories, and a sample pending seller request on first run:

| Role | Email | Password |
| :--- | :--- | :--- |
| **Buyer / Seller** | `demo@getgoods.com` | `password123` |
| **Admin** | `admin@getgoods.com` | `admin123` |

*(You can also click the Google icon on `/login` for instant sign-in to the demo Buyer/Seller account, or register a brand-new account on `/`.)*

---

## Project Structure

```text
.
├── app.py                  # Flask app, SQLite schema/seeding, and route handlers
├── requirements.txt        # Python dependencies (Flask, Werkzeug)
├── vercel.json             # Vercel function bundling configuration
├── templates/              # 16 Jinja2 HTML templates (buyer, seller, admin, auth)
│   ├── index.html
│   ├── login.html
│   ├── buyer.html
│   ├── product_details.html
│   ├── cart.html
│   ├── checkout.html
│   ├── user-profile.html
│   ├── dashboard.html
│   ├── products.html
│   ├── add-product.html
│   ├── seller-register.html
│   ├── seller-input-reg.html
│   ├── seller-submit.html
│   ├── admin_dashboard.html
│   ├── seller_requests.html
│   └── success.html
└── public/
    └── static/             # CSS, client-side JS, images, and seeded product assets
```

---

## Key Routes

| Route | Description |
| :--- | :--- |
| `/` | Sign Up page |
| `/login` | User login page |
| `/home` | Buyer storefront & catalog |
| `/product/<id>` | Product details page |
| `/cart` | Shopping cart |
| `/checkout` | Checkout & order confirmation |
| `/my-account` | User profile settings |
| `/my-purchases` | Order history |
| `/start-sell` | Seller onboarding intro |
| `/start-register` | Seller application form |
| `/seller-centre` | Seller dashboard |
| `/products` | Seller product management |
| `/add-product` | Create a new product listing |
| `/admin-dashboard` | Admin overview dashboard |
| `/seller-requests` | Approve/reject seller applications |

---

## Local Development

### Prerequisites
- Python 3.10+

### Setup & Run

**Windows (PowerShell):**
```powershell
git clone https://github.com/kenji0011/getgoods_web.git
cd getgoods_web
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

**macOS / Linux:**
```bash
git clone https://github.com/kenji0011/getgoods_web.git
cd getgoods_web
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000 (or http://127.0.0.1:5000/home).

---

## Deployment on Vercel

This repository is configured for zero-config Flask deployment on Vercel:
- **Entrypoint:** `app.py` (automatically detected by Vercel's Flask framework preset).
- **Static Assets:** Stored in `public/static/` so Vercel serves CSS, JavaScript, and seeded images directly from the Edge CDN at `/static/...`, while `vercel.json` excludes `public/**` from the Python function bundle.
- **Environment Variable (Optional):** Set `GETGOODS_SECRET_KEY` in Vercel Project Settings for custom session signing.
- **Storage Mode:** On Vercel, SQLite and runtime uploads use ephemeral `/tmp` storage (`/tmp/getgoods.db` and `/tmp/getgoods_uploads`), meaning newly created accounts, orders, products, and uploads reset on cold starts. For persistent production storage, migrate SQLite to a hosted Postgres database (such as Neon via Vercel Marketplace) and store uploads in Vercel Blob.
