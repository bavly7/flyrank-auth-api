# Implementation Specs

## Stage 0: Setup
- [x] Initialize FastAPI app.
- [x] Setup Supabase client using `SUPABASE_URL` and `SUPABASE_KEY` from `.env`.
- [x] Ensure server runs on `localhost:8000` and logs successful connection.

## Stage 1: Open Auth
- [x] Create `POST /auth/signup` (expects email/password). Return 201 on success, 400 if missing.
- [x] Create `POST /auth/login`. Return 200 with JWT, 400 if empty, 401 on invalid credentials.

## Stage 2: The Gates
- [x] Create `GET /public/info`. Returns 200 with welcome message (no auth needed).
- [x] Create `GET /protected/profile`. Extract token from `Authorization: Bearer <token>`. Return 401 if missing.

## Stage 3 & 4: Token Verification & Middleware
- [x] Create a FastAPI Dependency (Middleware) to verify the Bearer token using `supabase.auth.get_user()`.
- [x] Apply this Dependency to `GET /protected/profile`. Return 200 with user data if valid, 401 if invalid/expired.
- [x] Create `POST /auth/logout` using the Dependency. Call Supabase signOut and return 204.

## Stage 5: Swagger UI Protection
- [x] Configure FastAPI's HTTPBearer security scheme so the "Authorize" padlock appears in `/docs`.
- [x] Apply this security scheme to all protected routes.