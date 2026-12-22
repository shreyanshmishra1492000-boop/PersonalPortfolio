# Portfolio FastAPI Backend

This backend provides public portfolio data, contact message storage, and a protected
content-management API for the portfolio admin dashboard. AI functionality is not implemented.

## Setup

From the repository root:

```powershell
py -3.11 -m venv backend/.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
```

Create a PostgreSQL database and set `DATABASE_URL` in `backend/.env`. Generate a
private signing secret and add it as `ADMIN_JWT_SECRET`:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Keep the generated value private and out of source control. In production, set
`APP_ENV=production` and `ADMIN_COOKIE_SECURE=true`.

Run migrations and seed idempotent portfolio data:

```powershell
cd backend
alembic upgrade head
python -m app.seed
python -m app.cli create-admin
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The CLI prompts for the admin email and password (twice); credentials are not
passed as command-line arguments. There is no public registration endpoint.

Swagger documentation is available at `http://127.0.0.1:8000/docs`.
The ReDoc interface is at `http://127.0.0.1:8000/redoc`.

## Frontend

Set `apiBaseUrl` in `frontend/js/data/site-config.js` to the backend origin
(for example, `http://127.0.0.1:8000`). Do not include `/api/v1` or credentials.
Add the frontend origin to `CORS_ORIGINS` in `backend/.env`, then serve the
frontend from the repository root:

```powershell
python -m http.server 4173 --directory frontend
```

The frontend is available at `http://localhost:4173`.
Open `http://localhost:4173/admin.html` to use the admin dashboard after creating
an admin account.

## Admin dashboard and session security

The dashboard uses the same API base URL configured in
`frontend/js/data/site-config.js`. It sends requests with Fetch credentials enabled.
Admin JWTs are only returned in an HttpOnly cookie; the browser JavaScript cannot
read the token. A CSRF value is returned by the login and current-session endpoints
and kept in memory by the dashboard for state-changing requests. Signing out revokes
the server-side session and clears the cookie. Sessions expire after
`ADMIN_JWT_TTL_MINUTES` (15 minutes by default). Login attempts are rate limited.

Admin API routes are under `/api/v1/admin`:

- `POST /auth/login`, `GET /auth/me`, `POST /auth/logout`
- `GET /stats`
- `GET|POST /projects`, `PATCH /projects/{project_id}`
- `GET /projects/categories`
- `GET|POST /skills`, `PATCH /skills/{skill_id}`
- `PATCH|DELETE /messages/{message_id}` and `GET /messages`

State-changing requests require the `X-CSRF-Token` header. Admin project, skill,
category, statistics, and contact-message data require an active admin session;
public endpoints do not expose private contact messages.

For deployment, prefer serving the frontend and API on same-site custom domains
(for example, `portfolio.example.com` and `api.portfolio.example.com`) or proxy the
API through the frontend origin. Configure the exact frontend origin in
`CORS_ORIGINS`. Same-site subdomains can use `ADMIN_COOKIE_SAMESITE=lax` and
`ADMIN_COOKIE_SECURE=true` over HTTPS. If the frontend and API are on different
sites, cross-site cookies require HTTPS, `ADMIN_COOKIE_SAMESITE=none`,
`ADMIN_COOKIE_SECURE=true`, and credentialed CORS for the exact frontend origin;
browser third-party-cookie restrictions can still prevent the session cookie from
working, which is why a same-site domain or same-origin proxy is preferred.
Never use `SameSite=None` without Secure cookies.

## API examples

```text
GET /api/v1/health
GET /api/v1/projects?page=1&page_size=2
GET /api/v1/projects?category=Generative%20AI
GET /api/v1/projects/seatdesk
GET /api/v1/skills?page=1&page_size=6&category=Backend
POST /api/v1/contact
```

PowerShell contact request:

```powershell
$body = @{
  name = "Test User"
  email = "test@example.com"
  subject = "Portfolio inquiry"
  message = "I would like to discuss a software project."
} | ConvertTo-Json

Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1:8000/api/v1/contact" `
  -ContentType "application/json" `
  -Body $body
```

## Tests

The default test database is isolated SQLite in memory:

```powershell
cd backend
pytest -q
```

For PostgreSQL-specific integration testing, set `TEST_DATABASE_URL` to an isolated PostgreSQL database:

```powershell
$env:TEST_DATABASE_URL="postgresql+psycopg://postgres:password@localhost:5432/portfolio_test"
pytest -q
```

The integration test is skipped unless `TEST_DATABASE_URL` contains a PostgreSQL URL.

Admin login and content-management tests use an isolated SQLite test database and
cover session expiry/revocation, CSRF, rate limiting, input validation, publication,
private message access, and content updates.

## Configuration

- `DATABASE_URL`: PostgreSQL SQLAlchemy connection URL.
- `TEST_DATABASE_URL`: optional isolated test database URL.
- `CORS_ORIGINS`: comma-separated frontend origins.
- `APP_ENV`: application environment name.
- `ADMIN_JWT_SECRET`: private signing secret, at least 32 characters.
- `ADMIN_JWT_TTL_MINUTES`: short-lived admin session duration, 5–60 minutes.
- `ADMIN_COOKIE_SECURE`: enable Secure cookies (required in production).
- `ADMIN_COOKIE_SAMESITE`: `lax`, `strict`, or `none` (`none` requires Secure).
- `ADMIN_LOGIN_MAX_ATTEMPTS`, `ADMIN_LOGIN_WINDOW_MINUTES`, `ADMIN_LOGIN_LOCKOUT_MINUTES`:
  database-backed login throttling limits.

Never commit `.env` or database credentials. Public endpoints return no contact-message records.
