# Security Policy

## Supported versions

| Version | Supported |
|---|---|
| main branch | ✅ |
| older tags / releases | ❌ |

## Reporting a vulnerability

Found something that shouldn't be? Please **do not open a public issue**.

- Email: **parsabotcreator@gmail.com** (or open a private security advisory via GitHub: *Security → Report a vulnerability*)
- Include reproduction steps, the affected route/file, and any impact assessment.

You will receive an acknowledgement within **72 hours**. Fixes are prioritised by severity and released on `main` as soon as ready; you will be credited in the release notes (unless you prefer to stay anonymous).

## Scope notes for Aurum

Aurum is a demo-grade Flask application. Known deliberate trade-offs, so you don't waste time reporting them:

- In development, `SECRET_KEY` and `ADMIN_SECRET_WORD` are generated randomly per process when not supplied. In production (`APP_ENV=production`), both must be provided through environment variables. Set stable, high-entropy values so sessions remain valid across restarts and multiple workers; never commit them.
- SQLite is the default storage; there is no rate limiting or account lockout, and no email verification.
- Sessions are cookie-based (Flask's signed session cookie), with CSRF tokens on every state-changing form and API call.

Anything beyond these trade-offs — auth bypass, CSRF gaps, SQL injection, XSS in templates, privilege escalation on `/admin/` — is a genuine vulnerability and very much wanted as a report.
