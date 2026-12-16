# Aurum ☕

Aurum is a luxury **café & patisserie** experience — artisan coffee, golden pastries and handcrafted elegance. Built with **Flask** and **SQLAlchemy** on top of the original pure HTML/CSS/JS front-end: same golden aesthetic, now a real full-stack app.

## ✨ Features

- ☕ **Database-driven menu** — coffee, patisserie and boulangerie categories, seeded with a full menu
- 🔐 **User accounts** — register / login / logout with Werkzeug password hashing and CSRF protection on every form and API call
- 🛒 **Interactive cart** — AJAX add / update / remove with no page reloads, animated cart badge, guest carts merged into your account at login
- 📦 **Orders** — checkout, order confirmation page and full order history
- 📅 **Table reservations** — book a table (guests, date, time) straight from the home page
- 🔎 **Menu interactivity** — category filter tabs and live search
- 🔔 **Toast notifications** for every cart and order action
- 🎨 The original effects kept intact: particles, cursor glow, magnetic buttons, ripple clicks, 3D card tilt and scroll reveals
- 📱 Fully responsive (mobile and desktop)

## 🚀 Getting started

```bash
pip install -r requirements.txt
python seed.py      # create the menu + demo users
python app.py
```

Then open in your browser: `http://127.0.0.1:5000`

Demo account: **`aurum_demo` / `aurum-demo-2024`**

## ⚙️ Configuration (environment variables)

| Variable | Description | Default (dev only) |
|---|---|---|
| `SECRET_KEY` | Flask session/CSRF secret | `dev-secret-key-change-me-in-production` |
| `DATABASE_URL` | SQLAlchemy database URI | `sqlite:///aurum.db` |

## 🗂 Project structure

```
app.py            Flask app: routes, auth, cart API, orders, reservations
models.py         User, Item, CartItem, Order, OrderItem, Reservation
seed.py           Menu + demo users
templates/        Jinja templates (base layout, pages, auth, cart, orders)
static/           style.css, script.js (original effects), app.js (cart/menu interactions)
assets/img/       Photography
```

## 🛠 Routes

| Route | Description |
|---|---|
| `/` | Home with featured items + reservation form |
| `/menu/` | Full menu with filters and live search |
| `/about/`, `/bakers/` | Story and team |
| `/register/`, `/login/`, `/logout/` | Account management |
| `/cart/` | Cart with quantity steppers |
| `/checkout/` | Place an order (requires sign-in) |
| `/orders/`, `/orders/<id>/` | Order history and detail |
| `POST /reserve/` | Table reservation |
| `POST /api/cart/add` · `update` · `remove`, `GET /api/cart/count` | Cart JSON API |

---

Made with ✦ by [@ParsaEynali](https://github.com/ParsaEynali) — originally a pure front-end experience, now a full-stack café.
