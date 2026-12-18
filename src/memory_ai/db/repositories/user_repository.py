from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from memory_ai.db.models.user import User
from memory_ai.db.repositories.base import UNSET, BaseRepository, _UnsetType


class UserRepository(BaseRepository[User]):
    """Database operations for ``User`` records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db, User)

    def create(
        self,
        *,
        email: str | None = None,
        display_name: str | None = None,
    ) -> User:
        user = User(email=email, display_name=display_name)
        return self._save(user)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return self.db.scalar(stmt)

    def list_users(self, *, limit: int = 100, offset: int = 0) -> list[User]:
        stmt = select(User).order_by(User.id.asc()).limit(limit).offset(offset)
        return list(self.db.scalars(stmt))

    def update(
        self,
        user: User,
        *,
        email: str | None | _UnsetType = UNSET,
        display_name: str | None | _UnsetType = UNSET,
    ) -> User:
        return self._apply_updates(
            user,
            email=email,
            display_name=display_name,
        )
