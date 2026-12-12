from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import (
    DEMO_MODE,
    DEMO_USER_EMAIL,
    DEMO_ADMIN_EMAIL,
    DEMO_DATABASE_CONFIRMATION,
)
from app.core.dependencies import get_current_user
from app.core.security import verify_password, create_access_token, hash_password, decode_access_token
from app.db.database import get_db, get_demo_db
from app.models import User
from app.schemas.user import UserCreate, UserLogin, UserResponse, ChangePasswordRequest
from app.services.auth_service import register_user


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    user_data: UserCreate,
    db: Session = Depends(get_db),
):
    try:
        return register_user(db, user_data)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post("/login")
def login(
    credentials: UserLogin,
    db: Session = Depends(get_db),
):
    email = credentials.email.strip().lower()

    user = db.scalar(
        select(User).where(User.email == email)
    )

    if not user or not verify_password(
        credentials.password,
        user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(subject=user.id)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": UserResponse.model_validate(user),
    }


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):
    return current_user



@router.post("/change-password")
def change_password(
    password_data: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    authorization = request.headers.get("Authorization", "")
    scheme, separator, token = authorization.partition(" ")

    if separator and scheme.lower() == "bearer" and token:
        token_payload = decode_access_token(token.strip())
        if token_payload.get("db") == "demo":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Password changes are disabled for demo accounts",
            )

    if not verify_password(
        password_data.current_password,
        current_user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )

    if verify_password(
        password_data.new_password,
        current_user.password_hash,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="New password must be different from the current password",
        )

    current_user.password_hash = hash_password(password_data.new_password)
    db.add(current_user)
    db.commit()

    return {"message": "Password updated successfully"}


@router.post("/demo/{role}")
def demo_login(
    role: str,
    db: Session = Depends(get_demo_db),
):
    # Demo login is deliberately unavailable unless explicitly enabled.
    if not DEMO_MODE or DEMO_DATABASE_CONFIRMATION != "isolated-demo-db":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Demo access is disabled",
        )

    if role not in {"user", "admin"}:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unknown demo account type",
        )

    demo_email = DEMO_USER_EMAIL if role == "user" else DEMO_ADMIN_EMAIL
    if not demo_email:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="This demo account is not configured",
        )

    user = db.scalar(
        select(User).where(User.email == demo_email)
    )
    if user is None or user.role != role:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="This demo account is not available",
        )

    access_token = create_access_token(subject=user.id, database="demo")
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user": UserResponse.model_validate(user),
    }
