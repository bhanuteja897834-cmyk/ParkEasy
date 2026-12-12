import os
from pathlib import Path

from dotenv import load_dotenv


# Load environment variables from backend/.env
ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_PATH)


# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError("DATABASE_URL is not configured")


# Authentication configuration
SECRET_KEY = os.getenv("SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

try:
    ACCESS_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )
except ValueError as exc:
    raise ValueError(
        "ACCESS_TOKEN_EXPIRE_MINUTES must be an integer"
    ) from exc


if not SECRET_KEY or len(SECRET_KEY) < 32:
    raise ValueError("SECRET_KEY must contain at least 32 characters")

if ACCESS_TOKEN_EXPIRE_MINUTES <= 0:
    raise ValueError("Token expiration must be positive")

# Comma-separated browser origins allowed to call this API.
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]


# Demo access must only be enabled on a dedicated demo backend/database.
DEMO_MODE = os.getenv("DEMO_MODE", "false").strip().lower() in {
    "1", "true", "yes"
}
DEMO_USER_EMAIL = os.getenv("DEMO_USER_EMAIL", "").strip().lower()
DEMO_ADMIN_EMAIL = os.getenv("DEMO_ADMIN_EMAIL", "").strip().lower()


# Explicit guard: demo login must run on a separately confirmed demo database.
DEMO_DATABASE_CONFIRMATION = os.getenv(
    "DEMO_DATABASE_CONFIRMATION", ""
).strip()
