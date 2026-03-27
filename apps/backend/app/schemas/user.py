"""User-related schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field

from app.models.user import UserRole


class UserBase(BaseModel):
    """Base user schema with common fields."""

    email: EmailStr
    name: str | None = None


class UserCreate(UserBase):
    """Schema for creating a new user."""

    password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.STUDENT


class UserUpdate(BaseModel):
    """Schema for updating a user."""

    name: str | None = None
    image: str | None = None


class UserResponse(UserBase):
    """Schema for user response."""

    id: UUID
    role: UserRole
    image: str | None = None
    email_verified: datetime | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class UserListResponse(BaseModel):
    """Schema for listing users."""

    id: UUID
    email: str
    name: str | None
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class UserProfile(BaseModel):
    """Schema for user profile (self-view with more details)."""

    id: UUID
    email: str
    name: str | None
    image: str | None
    role: UserRole
    email_verified: datetime | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AdminUserUpdate(BaseModel):
    """Schema for admin updating a user."""

    name: str | None = None
    email: EmailStr | None = None


class UserStats(BaseModel):
    """Schema for user statistics."""

    total_users: int
    active_users: int
    inactive_users: int
    users_by_role: dict[str, int]
    new_users_this_week: int


class UserListWithTotal(BaseModel):
    """Schema for paginated user list with total count."""

    users: list[UserListResponse]
    total: int
