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
