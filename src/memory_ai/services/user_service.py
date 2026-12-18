from __future__ import annotations

from uuid import UUID

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from memory_ai.db.models.user import User
from memory_ai.schemas.user import UserCreate
from memory_ai.services.base import BaseService
from memory_ai.services.exceptions import ConflictError


class UserService(BaseService):
    """Business operations for user records."""

    def __init__(self, db: Session) -> None:
        super().__init__(db)

    def create_user(self, payload: UserCreate) -> User:
        if payload.email is not None and self.users.get_by_email(payload.email) is not None:
            raise ConflictError(f"User with email {payload.email!r} already exists.")

        try:
            with self._transaction():
                user = self.users.create(
                    email=payload.email,
                    display_name=payload.display_name,
                )
        except IntegrityError as exc:
            raise ConflictError(
                f"User with email {payload.email!r} already exists."
            ) from exc

        return user

    def get_user(self, user_id: UUID) -> User:
        return self._require_user(user_id)
