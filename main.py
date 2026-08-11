# --- Stage 0: Setup ---

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from supabase import AuthApiError, Client, create_client

# Resolve project root so .env loads reliably regardless of process cwd
PROJECT_ROOT = Path(__file__).resolve().parent

# Load environment variables from .env before any os.getenv() calls
load_dotenv(PROJECT_ROOT / ".env")

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# Module-level client; initialized during app startup after env validation
supabase: Client | None = None


def _write_blocked(error_message: str) -> None:
    """Record connection failures in BLOCKED.md instead of guessing fixes."""
    with open(PROJECT_ROOT / "BLOCKED.md", "w", encoding="utf-8") as blocked_file:
        blocked_file.write(f"# Blocked\n\n{error_message}\n")


def _clear_blocked() -> None:
    """Remove BLOCKED.md once Supabase initializes successfully."""
    blocked_path = PROJECT_ROOT / "BLOCKED.md"
    if blocked_path.exists():
        blocked_path.unlink()


def _validate_supabase_env() -> tuple[str, str]:
    """
    Ensure required Supabase env vars are present and non-empty.
    Never log or print the actual key values.
    """
    assert SUPABASE_URL is not None, "SUPABASE_URL is not set in .env"
    assert SUPABASE_KEY is not None, "SUPABASE_KEY is not set in .env"

    url = SUPABASE_URL.strip()
    key = SUPABASE_KEY.strip()

    if not url:
        raise ValueError("SUPABASE_URL is empty in .env")
    if not key:
        raise ValueError("SUPABASE_KEY is empty in .env")
    if not url.startswith("https://"):
        raise ValueError("SUPABASE_URL must start with https://")

    return url, key


def _initialize_supabase(url: str, key: str) -> Client:
    """
    Create and validate the Supabase client using env-backed URL and publishable key.
    Session lookup is a lightweight SDK call that confirms credentials are accepted.
    """
    client = create_client(url, key)
    client.auth.get_session()
    return client


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup: validate env vars, create Supabase client, and log connection status."""
    global supabase

    # Reload .env at startup in case the process cwd differs from project root
    load_dotenv(PROJECT_ROOT / ".env")

    try:
        url, key = _validate_supabase_env()
    except (AssertionError, ValueError) as exc:
        error = f"Invalid Supabase configuration: {exc}"
        _write_blocked(error)
        raise RuntimeError(error) from exc

    try:
        supabase = _initialize_supabase(url, key)
        _clear_blocked()
        print("Successfully connected to Supabase")
    except Exception as exc:
        error = f"Supabase connection failed: {exc}"
        _write_blocked(error)
        raise RuntimeError(error) from exc

    yield


app = FastAPI(
    title="FlyRank Auth API",
    description="FastAPI + Supabase authentication service",
    lifespan=lifespan,
)


@app.get("/")
async def root():
    """Simple health route to confirm the server is running."""
    return {"status": "ok", "message": "Server is running"}


# --- Stage 1: Open Auth ---


class AuthRequest(BaseModel):
    """Signup/login payload; fields are optional so missing inputs return 400, not 422."""
    email: str | None = None
    password: str | None = None


def _get_supabase() -> Client:
    """Return the initialized Supabase client or fail fast if startup did not complete."""
    if supabase is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Supabase client is not initialized",
        )
    return supabase


def _validate_auth_inputs(email: str | None, password: str | None) -> tuple[str, str]:
    """Reject missing or blank credentials with 400 before calling Supabase."""
    if email is None or password is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and password are required",
        )

    cleaned_email = email.strip()
    cleaned_password = password.strip()

    if not cleaned_email or not cleaned_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and password are required",
        )

    return cleaned_email, cleaned_password


@app.post("/auth/signup", status_code=status.HTTP_201_CREATED)
async def signup(payload: AuthRequest):
    """Register a new user via Supabase Auth; returns 201 when signup succeeds."""
    email, password = _validate_auth_inputs(payload.email, payload.password)
    client = _get_supabase()

    try:
        # Delegate user creation to Supabase; credentials never leave the auth service
        response = client.auth.sign_up({"email": email, "password": password})
    except AuthApiError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    return {
        "message": "Signup successful",
        "user": {
            "id": response.user.id,
            "email": response.user.email,
        },
    }


@app.post("/auth/login", status_code=status.HTTP_200_OK)
async def login(payload: AuthRequest):
    """Authenticate with email/password and return the Supabase session JWT."""
    email, password = _validate_auth_inputs(payload.email, payload.password)
    client = _get_supabase()

    try:
        # Valid credentials yield a session containing the access token (JWT)
        response = client.auth.sign_in_with_password(
            {"email": email, "password": password}
        )
    except AuthApiError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        ) from exc

    if not response.session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials",
        )

    return {
        "access_token": response.session.access_token,
        "token_type": "bearer",
    }


# --- Stage 2: The Gates ---


@app.get("/public/info", status_code=status.HTTP_200_OK)
async def public_info():
    """Open route: no authentication required."""
    return {"message": "Welcome to the FlyRank Auth API"}


# --- Stage 3 & 4: Token Verification & Middleware ---

# --- Stage 5: Swagger UI Protection ---

# HTTPBearer registers the Authorize padlock in Swagger UI for protected routes
bearer_scheme = HTTPBearer(auto_error=False)


async def verify_token(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme),
    ],
) -> dict:
    """
    FastAPI dependency: extract Bearer token and validate it with Supabase.
    Returns the verified user and token for downstream protected handlers.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization token",
        )

    token = credentials.credentials.strip()
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authorization token",
        )

    client = _get_supabase()

    try:
        # Ask Supabase to resolve the JWT into a live user record
        user_response = client.auth.get_user(token)
    except AuthApiError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from exc

    if user_response is None or user_response.user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        )

    return {"token": token, "user": user_response.user}


@app.get(
    "/protected/profile",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(bearer_scheme)],
)
async def protected_profile(current_user: Annotated[dict, Depends(verify_token)]):
    """
    Protected route: Bearer token is verified via dependency before returning profile data.
    """
    user = current_user["user"]

    return {
        "user": {
            "id": user.id,
            "email": user.email,
        },
    }


@app.post(
    "/auth/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(bearer_scheme)],
)
async def logout(current_user: Annotated[dict, Depends(verify_token)]):
    """
    Sign the user out through Supabase after the Bearer token passes verification.
    Returns 204 with no response body on success.
    """
    client = _get_supabase()
    token = current_user["token"]

    try:
        # Load the JWT into the client session so auth.sign_out can revoke it server-side
        client.auth.set_session(access_token=token, refresh_token="")
        client.auth.sign_out()
    except AuthApiError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from exc

    return Response(status_code=status.HTTP_204_NO_CONTENT)


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "8000"))
    uvicorn.run("main:app", host="localhost", port=port, reload=True)
