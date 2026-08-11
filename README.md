# FlyRank Week 4 — Auth API

A FastAPI backend that implements user authentication with [Supabase Auth](https://supabase.com/docs/guides/auth). This project was built as a staged assignment: each stage adds a layer of functionality, from basic setup through protected routes and Swagger UI integration.

## Assignment Overview

The goal of this assignment is to build a secure authentication API in Python using FastAPI and Supabase. Rather than handling passwords or JWT validation manually, the app delegates identity management to Supabase while the API focuses on:

- Exposing clear HTTP endpoints for signup, login, and logout
- Separating **public** routes (open to anyone) from **protected** routes (require a valid Bearer token)
- Enforcing consistent status codes across all endpoints
- Documenting the API with interactive Swagger UI at `/docs`

The work is organized into six stages (0–5), tracked in `SPECS.md` and implemented incrementally in `main.py`.

## Tech Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3.10+ |
| Framework | FastAPI |
| Auth provider | Supabase (`supabase` PyPI package) |
| Server | Uvicorn |
| Config | `python-dotenv` |
| API docs | Built-in Swagger UI |

## What We Built

### Stage 0 — Setup
- FastAPI application with startup lifespan hook
- Supabase client initialized from environment variables
- Connection validation on startup with a success log message

### Stage 1 — Open Auth
- `POST /auth/signup` — register a new user with email and password
- `POST /auth/login` — authenticate and receive a JWT access token

### Stage 2 — The Gates
- `GET /public/info` — open endpoint, no authentication required
- `GET /protected/profile` — requires an `Authorization: Bearer <token>` header

### Stage 3 & 4 — Token Verification & Middleware
- `verify_token` FastAPI dependency that validates JWTs via `supabase.auth.get_user(token)`
- Protected profile returns real user data when the token is valid
- `POST /auth/logout` — signs the user out through Supabase and returns no content

### Stage 5 — Swagger UI Protection
- `HTTPBearer` security scheme so the **Authorize** padlock appears in `/docs`
- Security applied to all protected routes for easy testing in the browser

## Project Structure

```
week_4/
├── main.py           # FastAPI app and all endpoints
├── requirements.txt  # Python dependencies
├── .env              # Supabase credentials (not committed)
├── .gitignore        # Keeps .env out of version control
├── SPECS.md          # Assignment checklist (all stages complete)
├── RULES.md          # Architecture and coding rules
└── README.md         # This file
```

## Getting Started

### 1. Clone and install dependencies

```bash
git clone <your-repo-url>
cd week_4
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
```

### 2. Configure environment variables

Create a `.env` file in the project root (see `.env.example` pattern below):

```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_publishable_or_anon_key
PORT=8000
```

Get these values from your [Supabase project dashboard](https://supabase.com/dashboard) under **Project Settings → API**.

> **Never commit `.env` or hardcode keys in source code.**

### 3. Run the server

```bash
python main.py
```

Or with Uvicorn directly:

```bash
python -m uvicorn main:app --host localhost --port 8000 --reload
```

Open [http://localhost:8000/docs](http://localhost:8000/docs) for interactive API documentation.

## API Endpoints

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/` | No | Health check |
| `GET` | `/public/info` | No | Welcome message |
| `POST` | `/auth/signup` | No | Register a new user |
| `POST` | `/auth/login` | No | Login and receive JWT |
| `GET` | `/protected/profile` | Bearer token | Get authenticated user profile |
| `POST` | `/auth/logout` | Bearer token | Sign out and invalidate session |

### Example: Signup

```bash
curl -X POST http://localhost:8000/auth/signup \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "yourpassword"}'
```

**Response `201`**
```json
{
  "message": "Signup successful",
  "user": {
    "id": "...",
    "email": "user@example.com"
  }
}
```

### Example: Login

```bash
curl -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "yourpassword"}'
```

**Response `200`**
```json
{
  "access_token": "<jwt>",
  "token_type": "bearer"
}
```

### Example: Protected Profile

```bash
curl http://localhost:8000/protected/profile \
  -H "Authorization: Bearer <jwt>"
```

**Response `200`**
```json
{
  "user": {
    "id": "...",
    "email": "user@example.com"
  }
}
```

## Status Codes

The API follows strict status code conventions defined in `RULES.md`:

| Code | Meaning |
|------|---------|
| `201` | Successful signup |
| `200` | Successful login or data read |
| `204` | Successful logout (no body) |
| `400` | Missing or invalid request inputs |
| `401` | Missing, incorrect, or expired token |

## Using Swagger UI

1. Start the server and open [http://localhost:8000/docs](http://localhost:8000/docs)
2. Call `POST /auth/login` to get an `access_token`
3. Click the **Authorize** button (padlock icon) at the top
4. Paste the token and click **Authorize**
5. Try `GET /protected/profile` or `POST /auth/logout`

Protected routes show a padlock icon in the docs because they use the `HTTPBearer` security scheme.

## Architecture Notes

- **Environment-first config** — all secrets live in `.env`, loaded via `python-dotenv`
- **Dependency injection** — `verify_token` is a reusable FastAPI dependency shared by protected routes
- **Supabase as source of truth** — user creation, login, token validation, and logout are handled by Supabase Auth
- **Fail-safe startup** — missing or invalid Supabase credentials are written to `BLOCKED.md` instead of silently continuing

## License

This project was completed as part of the FlyRank program. Use and modify as needed for learning purposes.
