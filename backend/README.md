# Backend Setup

This folder contains the FastAPI backend for the project.

## Setup

1. Create a Neon project and copy the connection string into `backend/.env`.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the API:

```bash
uvicorn app.main:app --reload
```

Tables are created automatically at startup via `init_db()` when `DATABASE_URL` is configured.

## Environment

Copy `backend/.env.example` to `backend/.env` and set these values:

- `DATABASE_URL` for Neon Postgres (asyncpg driver, SSL required)
- `JWT_SECRET`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` for OTP emails

## Health Check

`GET /health` confirms the application is running and also performs a `SELECT 1` against Neon. If the database is not configured yet, it fails gracefully with a clear JSON error instead of crashing the app.
