# Aurum ☕

Aurum is a luxury **café & patisserie** experience — artisan coffee, golden pastries and handcrafted elegance. Built with **Flask** and **SQLAlchemy** on top of the original pure HTML/CSS/JS front-end: same golden aesthetic, now a real full-stack app.

## ✨ Features

- ☕ **Database-driven menu** — coffee, patisserie and boulangerie categories, seeded with a full menu
- 🛡 **Admin panel** — secret-word gated back office: dashboard stats, menu management (create/edit/hide/delete), order status workflow, reservations and users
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
python seed.py      # create the menu items
python app.py
```

Then open in your browser: `http://127.0.0.1:5000`

The seed script creates menu items only. Register an account through the app; grant administrator access manually in your database, and configure a unique `ADMIN_SECRET_WORD` before using the admin panel.

## 🌐 About GitHub Pages

> ⚠️ **This app cannot run on GitHub Pages — please don't enable it for this repo.**

GitHub Pages only serves **static files** (HTML/CSS/JS). Since v1.1.0, Aurum is a real server-side application: Flask routes, an SQLAlchemy database, sessions, a cart API and an admin panel. None of that can execute on Pages — enabling it would only publish a broken, unstyled shell with dead links.

Instead, run it where Python runs:

- **Locally** — the three commands above, then open `http://127.0.0.1:5000`
- **Free Python hosts** — [PythonAnywhere](https://www.pythonanywhere.com), [Render](https://render.com) or [Railway](https://railway.app) all run Flask out of the box
- **The static era** — the pure front-end version lives on as the [v1.0.0 tag](https://github.com/ParsaEynali/Aurum/releases/tag/v1.0.0) if you only need a visual preview

## ⚙️ Configuration (environment variables)

| Variable | Description | Default (dev only) |
|---|---|---|
| `SECRET_KEY` | Flask session/CSRF secret | Random per process in development; required in production |
| `DATABASE_URL` | SQLAlchemy database URI | `sqlite:///aurum.db` |
| `APP_ENV` | Set to `production` to require both secrets | unset |
| `SESSION_COOKIE_SECURE` | Set to `true` when served over HTTPS | `false` |
| `ADMIN_SECRET_WORD` | Extra unlock layer for the admin panel | Random per process in development; required in production |

## 🛡 Admin panel

Register an account, then grant it administrator access by setting its `is_admin` field to `true` in the database. Sign in with that account, open **Admin** in the navigation and enter the configured secret word (`ADMIN_SECRET_WORD`). Do not use a shared or publicly documented administrator account.

| Area | What you can do |
|---|---|
| Dashboard | Revenue, order / item / user / reservation counts, latest activity |
| Menu | Create, edit, hide/show and delete items (name, category, description, price, image, featured) |
| Orders | Full list with items and notes; move orders through `received → preparing → ready → completed` |
| Reservations | Review and remove table bookings |
| Users | See everyone registered |

The panel is protected by three layers: login, the `is_admin` flag, and the secret word.

## 🗂 Project structure

```
app.py            Flask app: routes, auth, cart API, orders, reservations, admin panel
models.py         User, Item, CartItem, Order, OrderItem, Reservation
seed.py           Menu items only; it does not create user accounts
smoke_test.py     End-to-end checks: pages, auth, cart, orders, admin
templates/        Jinja templates (base layout, pages, auth, cart, orders, admin)
static/           style.css, script.js (original effects), app.js (cart/menu interactions)
.github/          CI workflow, PR and issue templates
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
| `/admin/` (+ `/admin/items`, `/admin/orders`, `/admin/reservations`, `/admin/users`) | Admin panel (staff only) |
| `POST /api/cart/add` · `update` · `remove`, `GET /api/cart/count` | Cart JSON API |

---

## 🤝 Project docs

| Document | Purpose |
|---|---|
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to set up, code style, and open pull requests |
| [CHANGELOG.md](CHANGELOG.md) | Every release and what changed |
| [SECURITY.md](SECURITY.md) | How to report vulnerabilities (please don't open public issues for them) |
| [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) | Community standards |
| [TERMS.md](TERMS.md) | Terms of service for the demo application |

Made with ❤️💙 by [@ParsaEynali](https://github.com/ParsaEynali) — originally a pure front-end experience, now a full-stack café.
