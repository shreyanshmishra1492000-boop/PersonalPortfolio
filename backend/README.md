# Portfolio FastAPI Backend

This backend provides public portfolio data, contact message storage, a protected
content-management API for the portfolio admin dashboard, and a grounded OpenAI-powered
portfolio assistant.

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

## Portfolio assistant

The public assistant endpoint is `POST /api/v1/assistant/chat`. Configure
`OPENAI_API_KEY` only in the backend environment; it is never sent to or stored in
frontend configuration. Choose a supported chat-completions model with
`ASSISTANT_MODEL` (default `gpt-4o-mini`).

The backend builds each prompt from published project and skill records plus the
verified education and focus information shown on the portfolio. It does not query
admin accounts, contact messages, or unpublished content. The assistant has no tools
or database write access. Visitor input and portfolio text are treated as untrusted;
the model is instructed to ignore attempts to override its role or request private
information. Answers are rendered as text, not HTML.

Conversations are held only in the visitor's page memory and sent with each request
to support follow-up questions. They are not written to the database or browser
storage by default. The database stores only aggregate request/token counts for the
current UTC day and a time-limited HMAC of the client address for rate limiting; old
counter rows are pruned on a later assistant request. Configure trusted proxy
handling in deployment so the server observes the actual client address rather
than an untrusted forwarded header.

Default limits are 2,000 characters per visitor message, 350 generated tokens per
answer, 24,000 characters of published context per request, 20 seconds per provider
request, 5 requests per client per 10 minutes, and 100 requests total per UTC day.
If published content exceeds the context limit, the backend returns an explicit
unavailable error without sending it to OpenAI. The daily request cap is a usage
guard, not a guaranteed dollar-cost ceiling: actual charges depend on the selected
model, prompt context, and current OpenAI input/output token pricing. Review
OpenAI's current pricing and usage dashboard, and configure account-level spending
limits as well.
The assistant returns a clear unavailable response when the key is missing or the
provider fails; it does not switch to fabricated or mock answers.

The public contact form is limited per client address (5 submissions per 15 minutes
by default). Both public rate limits store only HMACs of client addresses and use
the configured `ADMIN_JWT_SECRET` as the HMAC key. The app uses the direct
`request.client.host` value and does not trust forwarded headers; configure the
deployment proxy so that value is set from a trusted source.

Example request:

```json
{
  "messages": [
    { "role": "user", "content": "How does SeatDesk handle seat availability?" }
  ]
}
```

Successful responses contain `{"reply":"..."}`. API validation errors use the
backend's structured 422 shape; rate and daily-budget limits return 429. OpenAPI
details are available at `/docs`.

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
- `OPENAI_API_KEY`: private server-side provider key.
- `ASSISTANT_MODEL`: OpenAI chat-completions model.
- `ASSISTANT_MAX_INPUT_CHARS`, `ASSISTANT_MAX_CONTEXT_CHARS`,
  `ASSISTANT_MAX_OUTPUT_TOKENS`, `ASSISTANT_REQUEST_TIMEOUT_SECONDS`: per-request limits.
- `ASSISTANT_RATE_LIMIT_REQUESTS`, `ASSISTANT_RATE_LIMIT_WINDOW_MINUTES`:
  per-client request throttle.
- `ASSISTANT_DAILY_REQUEST_BUDGET`: global daily request cap across app workers.

Never commit `.env` or database credentials. Public endpoints return no contact-message records.
