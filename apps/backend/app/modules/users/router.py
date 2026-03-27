"""User API endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import CurrentUser, AdminUser
from app.models.user import UserRole
from app.repositories.user import UserRepository
from app.schemas.common import ApiResponse
from app.schemas.user import (
    UserResponse,
    UserUpdate,
    UserProfile,
    UserListResponse,
    AdminUserUpdate,
    UserStats,
    UserListWithTotal,
)

router = APIRouter()


@router.get("/me", response_model=ApiResponse[UserProfile])
async def get_current_user_profile(
    current_user: CurrentUser,
) -> ApiResponse[UserProfile]:
    """Get the current user's profile."""
    return ApiResponse(data=UserProfile.model_validate(current_user))


@router.patch("/me", response_model=ApiResponse[UserProfile])
async def update_current_user(
    current_user: CurrentUser,
    user_update: UserUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserProfile]:
    """Update the current user's profile."""
    user_repo = UserRepository(db)

    update_data = user_update.model_dump(exclude_unset=True)
    if not update_data:
        return ApiResponse(data=UserProfile.model_validate(current_user))

    updated_user = await user_repo.update(current_user.id, **update_data)
    return ApiResponse(data=UserProfile.model_validate(updated_user))


@router.get("", response_model=ApiResponse[UserListWithTotal])
async def list_users(
    admin_user: AdminUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: int = 0,
    limit: int = 20,
    role: UserRole | None = None,
    search: str | None = Query(None, description="Search by name or email"),
    is_active: bool | None = Query(None, description="Filter by active status"),
) -> ApiResponse[UserListWithTotal]:
    """List all users with search and filters (admin only)."""
    user_repo = UserRepository(db)

    users, total = await user_repo.search_users(
        search=search,
        role=role,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )

    return ApiResponse(
        data=UserListWithTotal(
            users=[UserListResponse.model_validate(u) for u in users],
            total=total,
        ),
        meta={"skip": skip, "limit": limit, "total": total},
    )


@router.get("/stats", response_model=ApiResponse[UserStats])
async def get_user_stats(
    admin_user: AdminUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserStats]:
    """Get user statistics (admin only)."""
    user_repo = UserRepository(db)
    stats = await user_repo.get_stats()
    return ApiResponse(data=UserStats(**stats))


@router.get("/{user_id}", response_model=ApiResponse[UserResponse])
async def get_user(
    user_id: str,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserResponse]:
    """Get a user by ID. Users can only view their own profile unless admin."""
    try:
        uid = UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format",
        )

    # Non-admins can only view their own profile
    if current_user.role != UserRole.ADMIN and current_user.id != uid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(uid)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return ApiResponse(data=UserResponse.model_validate(user))


@router.patch("/{user_id}", response_model=ApiResponse[UserResponse])
async def admin_update_user(
    user_id: str,
    user_update: AdminUserUpdate,
    admin_user: AdminUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserResponse]:
    """Update a user's details (admin only)."""
    try:
        uid = UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format",
        )

    user_repo = UserRepository(db)

    # Check if email is being changed and if it's already in use
    if user_update.email:
        existing_user = await user_repo.get_by_email(user_update.email)
        if existing_user and existing_user.id != uid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already in use",
            )

    user = await user_repo.update_user_admin(
        uid,
        name=user_update.name,
        email=user_update.email,
    )

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return ApiResponse(data=UserResponse.model_validate(user))


@router.patch("/{user_id}/role", response_model=ApiResponse[UserResponse])
async def update_user_role(
    user_id: str,
    role: UserRole,
    admin_user: AdminUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserResponse]:
    """Update a user's role (admin only)."""
    try:
        uid = UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format",
        )

    # Prevent admin from changing their own role
    if admin_user.id == uid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot change your own role",
        )

    user_repo = UserRepository(db)
    user = await user_repo.update_role(uid, role)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return ApiResponse(data=UserResponse.model_validate(user))


@router.post("/{user_id}/deactivate", response_model=ApiResponse[UserResponse])
async def deactivate_user(
    user_id: str,
    admin_user: AdminUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserResponse]:
    """Deactivate a user account (admin only)."""
    try:
        uid = UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format",
        )

    # Prevent admin from deactivating themselves
    if admin_user.id == uid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot deactivate your own account",
        )

    user_repo = UserRepository(db)
    user = await user_repo.deactivate(uid)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return ApiResponse(data=UserResponse.model_validate(user))


@router.post("/{user_id}/activate", response_model=ApiResponse[UserResponse])
async def activate_user(
    user_id: str,
    admin_user: AdminUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[UserResponse]:
    """Activate a user account (admin only)."""
    try:
        uid = UUID(user_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID format",
        )

    user_repo = UserRepository(db)
    user = await user_repo.activate(uid)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    return ApiResponse(data=UserResponse.model_validate(user))
