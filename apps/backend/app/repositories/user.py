"""User repository with user-specific queries."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserRole
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    """Repository for User model with specialized queries."""

    def __init__(self, session: AsyncSession):
        super().__init__(User, session)

    async def get_by_email(self, email: str) -> User | None:
        """Get a user by email address."""
        result = await self.session.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def get_active_users(
        self,
        *,
        role: UserRole | None = None,
        skip: int = 0,
        limit: int = 100,
    ) -> list[User]:
        """Get all active users, optionally filtered by role."""
        query = select(User).where(User.is_active == True)  # noqa: E712

        if role:
            query = query.where(User.role == role)

        query = query.offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def email_exists(self, email: str) -> bool:
        """Check if an email is already registered."""
        user = await self.get_by_email(email)
        return user is not None

    async def update_role(self, user_id, role: UserRole) -> User | None:
        """Update a user's role."""
        return await self.update(user_id, role=role)

    async def deactivate(self, user_id) -> User | None:
        """Deactivate a user account."""
        return await self.update(user_id, is_active=False)

    async def activate(self, user_id) -> User | None:
        """Activate a user account."""
        return await self.update(user_id, is_active=True)

    async def search_users(
        self,
        *,
        search: str | None = None,
        role: UserRole | None = None,
        is_active: bool | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> tuple[list[User], int]:
        """Search users with filters, return users and total count."""
        query = select(User)

        # Apply search filter
        if search:
            search_pattern = f"%{search}%"
            query = query.where(
                or_(
                    User.name.ilike(search_pattern),
                    User.email.ilike(search_pattern),
                )
            )

        # Apply role filter
        if role:
            query = query.where(User.role == role)

        # Apply is_active filter
        if is_active is not None:
            query = query.where(User.is_active == is_active)

        # Get total count before pagination
        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.session.execute(count_query)
        total = total_result.scalar() or 0

        # Apply pagination and ordering
        query = query.order_by(User.created_at.desc()).offset(skip).limit(limit)
        result = await self.session.execute(query)
        users = list(result.scalars().all())

        return users, total

    async def get_stats(self) -> dict:
        """Get aggregated user statistics."""
        # Total users
        total_result = await self.session.execute(
            select(func.count()).select_from(User)
        )
        total_users = total_result.scalar() or 0

        # Active users
        active_result = await self.session.execute(
            select(func.count()).select_from(User).where(User.is_active == True)  # noqa: E712
        )
        active_users = active_result.scalar() or 0

        # Inactive users
        inactive_users = total_users - active_users

        # Users by role
        role_result = await self.session.execute(
            select(User.role, func.count())
            .select_from(User)
            .group_by(User.role)
        )
        users_by_role = {role.value: count for role, count in role_result.all()}

        # Ensure all roles are present
        for role in UserRole:
            if role.value not in users_by_role:
                users_by_role[role.value] = 0

        # New users this week
        one_week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        new_users_result = await self.session.execute(
            select(func.count())
            .select_from(User)
            .where(User.created_at >= one_week_ago)
        )
        new_users_this_week = new_users_result.scalar() or 0

        return {
            "total_users": total_users,
            "active_users": active_users,
            "inactive_users": inactive_users,
            "users_by_role": users_by_role,
            "new_users_this_week": new_users_this_week,
        }

    async def update_user_admin(
        self,
        user_id,
        *,
        name: str | None = None,
        email: str | None = None,
    ) -> User | None:
        """Admin update user details (name, email)."""
        update_data = {}
        if name is not None:
            update_data["name"] = name
        if email is not None:
            update_data["email"] = email

        if not update_data:
            return await self.get_by_id(user_id)

        return await self.update(user_id, **update_data)
