from fastapi import HTTPException, Request, status
from jwt.exceptions import InvalidTokenError
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import (
    DATABASE_URL,
    DEMO_MODE,
    DEMO_DATABASE_CONFIRMATION,
)
from app.core.security import decode_access_token


# Main application database.
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
)

# The demo database is a second database connection within the SAME API process.
DEMO_DATABASE_ENABLED = (
    DEMO_MODE
    and DEMO_DATABASE_CONFIRMATION == "isolated-demo-db"
)

if DEMO_DATABASE_ENABLED:
    demo_url = make_url(DATABASE_URL).set(database="parkeasy_demo")
    demo_engine = create_engine(
        demo_url,
        pool_pre_ping=True,
    )
    DemoSessionLocal = sessionmaker(
        bind=demo_engine,
        autocommit=False,
        autoflush=False,
    )
else:
    demo_engine = None
    DemoSessionLocal = None


class Base(DeclarativeBase):
    pass


def get_demo_db():
    """Database dependency used only by the public demo-login endpoint."""
    if not DEMO_DATABASE_ENABLED or DemoSessionLocal is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Demo access is not configured",
        )

    db = DemoSessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db(request: Request):
    """
    Select the database using the signed JWT scope.
    Normal tokens use the main database; demo tokens use the demo database.
    """
    authorization = request.headers.get("Authorization", "")
    token = ""

    scheme, separator, credentials = authorization.partition(" ")
    if separator and scheme.lower() == "bearer":
        token = credentials.strip()

    use_demo_database = False

    if token:
        try:
            payload = decode_access_token(token)
            use_demo_database = payload.get("db") == "demo"
        except (InvalidTokenError, ValueError, TypeError):
            # The authentication dependency will reject invalid tokens.
            use_demo_database = False

    if use_demo_database:
        if not DEMO_DATABASE_ENABLED or DemoSessionLocal is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Demo database access is disabled",
            )
        session_factory = DemoSessionLocal
    else:
        session_factory = SessionLocal

    db = session_factory()
    try:
        yield db
    finally:
        db.close()
