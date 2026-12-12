import os
import secrets

from sqlalchemy import select

from app.core.security import hash_password
from app.db.database import SessionLocal
from app.models import User


def ensure_demo_account(db, email: str, name: str, role: str) -> None:
    user = db.scalar(select(User).where(User.email == email))
    if user is not None:
        if user.role != role:
            raise RuntimeError(
                f"{email} exists with role {user.role!r}; expected {role!r}"
            )
        print(f"Existing demo {role} account verified: {email}")
        return

    # Random password is never displayed; demo sessions use the gated demo API.
    user = User(
        name=name,
        email=email,
        password_hash=hash_password(secrets.token_urlsafe(48)),
        role=role,
    )
    db.add(user)
    db.commit()
    print(f"Created demo {role} account: {email}")


def main() -> None:
    if os.getenv("DEMO_MODE", "false").strip().lower() != "true":
        raise SystemExit("Set DEMO_MODE=true on the isolated demo backend first.")
    if os.getenv("DEMO_DATABASE_CONFIRMATION") != "isolated-demo-db":
        raise SystemExit("Confirm the isolated demo database before seeding.")

    user_email = os.getenv("DEMO_USER_EMAIL", "").strip().lower()
    admin_email = os.getenv("DEMO_ADMIN_EMAIL", "").strip().lower()
    if not user_email or not admin_email:
        raise SystemExit(
            "Set DEMO_USER_EMAIL and DEMO_ADMIN_EMAIL before running this script."
        )
    if user_email == admin_email:
        raise SystemExit("Demo user and demo admin must use different emails.")

    with SessionLocal() as db:
        ensure_demo_account(db, user_email, "ParkEasy Demo User", "user")
        ensure_demo_account(db, admin_email, "ParkEasy Demo Admin", "admin")


if __name__ == "__main__":
    main()
