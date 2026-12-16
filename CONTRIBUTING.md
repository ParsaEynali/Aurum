# Contributing to Aurum

Thank you for considering a contribution to Aurum — a luxury café & patisserie experience. Every pull request is reviewed, and even the smallest fix is treated like gold.

## 🛠 Getting started

```bash
git clone https://github.com/ParsaEynali/Aurum.git
cd Aurum
python -m venv .venv && source .venv/bin/activate   # optional but recommended
pip install -r requirements.txt
python seed.py      # menu + demo users
python app.py       # http://127.0.0.1:5000
```

Demo accounts (created by `seed.py`):

| Account | Password | Role |
|---|---|---|
| `aurum_demo` | `aurum-demo-2024` | customer |
| `aurelius` | `aurelius-2024` | admin |

## 🧪 Before you open a PR

Run the smoke tests — they cover every page, the auth flow, the cart, orders, reservations and the admin panel:

```bash
python smoke_test.py
```

All checks must pass. If you add a feature, add a check for it in `smoke_test.py` in the same style.

## 📏 House style

- **Python**: standard library + Flask/SQLAlchemy only, no new dependencies without discussion. Keep routes and helpers in `app.py`, models in `models.py`.
- **Templates**: Jinja2, extending `templates/base.html`; shared markup goes into `_macros.html`.
- **CSS**: append to `static/style.css` using the existing custom properties (`--gold`, `--bg-2`, …). Keep the dark, gold-on-black aesthetic.
- **JS**: vanilla JavaScript only, in `static/app.js` or `static/script.js`.
- **Secrets**: never commit keys or passwords. Configuration goes through environment variables (see README).

## 🔀 Pull requests

1. Fork the repository (or branch from `main`).
2. Keep the change focused — one feature or fix per PR.
3. Update `CHANGELOG.md` under **Unreleased**.
4. Fill in the PR template (`.github/PULL_REQUEST_TEMPLATE.md`).
5. CI runs the smoke tests automatically; it must be green before review.

## 🐛 Issues

Found a bug or have an idea? Open an issue with the templates in `.github/ISSUE_TEMPLATE/` — a reproducible example makes everything faster.

## 📜 License

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
