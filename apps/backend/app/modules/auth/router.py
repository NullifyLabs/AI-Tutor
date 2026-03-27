"""Authentication router for registration and login."""

from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from jose import jwt
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models.user import User, UserRole
from app.repositories.user import UserRepository
from app.schemas.common import ApiResponse
from app.schemas.user import UserResponse
from app.utils.security import hash_password, verify_password

settings = get_settings()
router = APIRouter()


class RegisterRequest(BaseModel):
    """Registration request schema."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str | None = None


class LoginRequest(BaseModel):
    """Login request schema."""

    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    """Token response schema."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


def create_access_token(user: User) -> tuple[str, int]:
    """Create a JWT access token for a user."""
    expires_delta = timedelta(minutes=settings.access_token_expire_minutes)
    expire = datetime.now(timezone.utc) + expires_delta

    payload = {
        "sub": str(user.id),
        "email": user.email,
        "name": user.name,
        "role": user.role.value,
        "exp": expire,
    }

    token = jwt.encode(payload, settings.auth_secret, algorithm=settings.auth_algorithm)
    return token, int(expires_delta.total_seconds())


@router.post("/register", response_model=ApiResponse[UserResponse])
async def register(
    data: RegisterRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserResponse]:
    """Register a new user."""
    user_repo = UserRepository(db)

    # Check if user already exists
    existing = await user_repo.get_by_email(data.email)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user with this email already exists",
        )

    # Create user
    created_user = await user_repo.create(
        email=data.email,
        name=data.name,
        password_hash=hash_password(data.password),
        role=UserRole.STUDENT,
        is_active=True,
        email_verified=datetime.now(timezone.utc),  # Auto-verify for now
    )
    await db.commit()
    await db.refresh(created_user)

    return ApiResponse(data=UserResponse.model_validate(created_user))


@router.post("/login", response_model=ApiResponse[TokenResponse])
async def login(
    data: LoginRequest,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[TokenResponse]:
    """Login and get an access token."""
    user_repo = UserRepository(db)

    # Find user
    user = await user_repo.get_by_email(data.email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Check password
    if not user.password_hash or not verify_password(data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    # Check if active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated",
        )

    # Create token
    access_token, expires_in = create_access_token(user)

    return ApiResponse(
        data=TokenResponse(
            access_token=access_token,
            expires_in=expires_in,
            user=UserResponse.model_validate(user),
        )
    )
