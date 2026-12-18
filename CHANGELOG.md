# Changelog

All notable changes to Aurum are documented in this file. The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.1] — 2026-12-16 — The Back Office

### Added
- Admin panel (`/admin/`) with secret-word unlock layer: dashboard stats, menu management, order status workflow (`received → preparing → ready → completed`), reservations and user lists
- `ADMIN_SECRET_WORD` environment variable for the admin unlock layer
- CI workflow (`.github/workflows/ci.yml`) running the seed and the full smoke test on push and pull requests
- Community files: `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `TERMS.md`, PR and issue templates

### Changed
- `seed.py` now makes `aurelius` an admin (idempotent — upgrades existing databases too)

## [1.1.0] — Full-stack café

### Added
- Flask + SQLAlchemy backend: database-driven menu, user accounts, cart, orders and reservations
- Register / login / logout with Werkzeug password hashing and CSRF protection on all forms and the cart API
- Interactive AJAX cart with animated badge and toast notifications; guest session carts merge into the account at login
- Checkout with order confirmation, order history and order detail pages (owner-scoped)
- Table reservation form on the home page
- Menu page category filters and live search
- Jinja templates replacing the static pages; assets moved to `static/`
- `seed.py` (menu + demo users) and `smoke_test.py` (end-to-end checks)

### Changed
- Site re-themed from bakery to café & patisserie with real copy replacing the placeholder text

## [1.0.0] — Aurum v1.0.0

### Added
- Luxury bakery front-end: 4 pages, gold-on-black, pure HTML/CSS/JS, zero dependencies
- Particles, cursor glow, magnetic buttons, ripple clicks, 3D card tilt and scroll reveals
