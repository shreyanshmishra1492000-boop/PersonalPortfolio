# Portfolio FastAPI Backend

This backend provides public portfolio data and contact message storage for the existing frontend.
It does not implement admin authentication or AI functionality.

## Setup

From the repository root:

```powershell
py -3.11 -m venv backend/.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
Copy-Item backend/.env.example backend/.env
```

Create a PostgreSQL database and set `DATABASE_URL` in `backend/.env`.

Run migrations and seed idempotent portfolio data:

```powershell
cd backend
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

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

## Configuration

- `DATABASE_URL`: PostgreSQL SQLAlchemy connection URL.
- `TEST_DATABASE_URL`: optional isolated test database URL.
- `CORS_ORIGINS`: comma-separated frontend origins.
- `APP_ENV`: application environment name.

Never commit `.env` or database credentials. Public endpoints return no contact-message records.
