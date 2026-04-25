# Flask Auth Notes

A small, production-minded Flask web app demonstrating secure user
authentication. Users sign up, log in, and store private text notes that only
they can see.

Built as a clean reference implementation that can be extended for any
project where authentication and per-user content are the core requirements.

## Features

- Sign up / log in / log out flow with `Flask-Login`
- Secure password hashing with `scrypt` (Werkzeug's recommended default)
- Email-based password reset using time-limited signed tokens (`itsdangerous`)
- Per-user text note submission, listing, and deletion (the "user-submitted text" surface)
- CSRF protection on every form via `Flask-WTF`
- Rate limiting on auth endpoints via `Flask-Limiter`
- Secure cookie defaults (`HttpOnly`, `SameSite=Lax`, `Secure` in production)
- Safe redirect handling on the `next` URL parameter
- SQLite by default; switch to PostgreSQL or MySQL with one env var
- Docker + docker-compose for one-command deployment
- Pytest suite covering registration, login, ownership, and reset tokens

## Tech stack

- **Python 3.12**, **Flask 3**
- **SQLAlchemy** ORM, **Flask-Migrate** for schema migrations
- **Flask-Login**, **Flask-WTF**, **Flask-Mail**, **Flask-Limiter**
- **Werkzeug** password hashing, **itsdangerous** signed tokens
- **gunicorn** as the production WSGI server
- Plain Jinja2 templates with hand-written CSS, no JS framework

## Project layout

```
flask-auth-portfolio/
├── app/
│   ├── __init__.py        # app factory + extension wiring
│   ├── models.py          # User, Note, reset-token helpers
│   ├── forms.py           # WTForms with server-side validation
│   ├── auth.py            # /auth/register, /login, /logout, /reset
│   ├── notes.py           # /notes CRUD (login required)
│   ├── main.py            # public landing page
│   ├── static/css/        # style.css
│   └── templates/         # base, index, auth/, notes/
├── tests/
│   └── test_auth.py       # pytest cases
├── config.py              # config class reading from .env
├── run.py                 # entry point
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

## Quick start (local virtualenv)

```bash
git clone <your-repo-url> flask-auth-portfolio
cd flask-auth-portfolio

python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
cp .env.example .env        # then edit SECRET_KEY at minimum

flask --app run.py run --debug
```

App is now at <http://127.0.0.1:5000>.

In development (`FLASK_ENV=development`) the password reset email is **not**
actually sent — the reset link is logged to the Flask console so you can copy
it into the browser without configuring SMTP.

## Quick start (Docker)

```bash
cp .env.example .env
docker compose up --build
```

App is now at <http://127.0.0.1:8000>.

## Configuration

All configuration lives in `.env` (see `.env.example`). The important keys:

| Variable           | Purpose                                          |
| ------------------ | ------------------------------------------------ |
| `SECRET_KEY`       | Signs session cookies and reset tokens. **Must** be a long random string in production. |
| `DATABASE_URL`     | SQLAlchemy URL. Defaults to SQLite. Use `postgresql+psycopg://...` for Postgres. |
| `MAIL_*`           | SMTP settings used to send password reset emails. |
| `RESET_TOKEN_MAX_AGE` | How long (seconds) reset links stay valid. Default: 3600. |
| `FLASK_ENV`        | `development` or `production`. Controls cookie `Secure` flag and email suppression. |

## Tests

```bash
pip install pytest
pytest -q
```

The suite spins up an in-memory SQLite database per test and covers:

- Registration creates a hashed password (not plaintext)
- Login succeeds with correct credentials, fails with wrong ones
- `/notes` redirects unauthenticated users to login
- One user cannot see another user's notes
- Password reset tokens round-trip cleanly and reject tampering

## Security notes

- Passwords hashed with `scrypt` (Werkzeug default; defends against GPU brute force)
- All forms include CSRF tokens; `Flask-WTF` validates them
- Sessions use `HttpOnly` and `SameSite=Lax` cookies; `Secure` is auto-enabled in production
- Login, registration, and password reset are rate-limited to make brute force expensive
- Password reset tokens are signed and time-limited (1 hour by default)
- The reset endpoint always responds the same way whether the email exists, so it cannot be used to enumerate accounts
- Note ownership is enforced server-side: a user requesting another user's note ID gets 403

## Extending

- Add fields to `User` (e.g. profile picture, role) in `app/models.py`, then run `flask db migrate && flask db upgrade`
- Replace SQLite with Postgres by setting `DATABASE_URL=postgresql+psycopg://user:pass@host:5432/db`
- Replace the notes feature in `app/notes.py` with whatever your domain needs — the auth layer stays the same
- Add an admin role by adding `is_admin` to `User` and a `@admin_required` decorator that checks `current_user.is_admin`

## Deploying to a VPS (sketch)

1. Provision a small Linux VPS, install Docker
2. Clone the repo, copy `.env.example` to `.env`, set a real `SECRET_KEY` and SMTP credentials
3. `docker compose up -d --build`
4. Put a TLS-terminating reverse proxy in front (Caddy or Nginx + Let's Encrypt) pointing to `127.0.0.1:8000`
5. For Postgres in production, add a `db:` service to `docker-compose.yml` and switch `DATABASE_URL`

## License

MIT — use it however you want.
