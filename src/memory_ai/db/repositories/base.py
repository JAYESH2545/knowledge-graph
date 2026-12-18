from __future__ import annotations

from typing import Generic, TypeVar
from uuid import UUID

from sqlalchemy.orm import Session

from memory_ai.db.base import Base

ModelT = TypeVar("ModelT", bound=Base)


class _UnsetType:
    """Sentinel type to distinguish omitted optional update parameters from None."""


UNSET = _UnsetType()


class BaseRepository(Generic[ModelT]):
    """Shared SQLAlchemy 2.x CRUD primitives without transaction commits."""

    def __init__(self, db: Session, model: type[ModelT]) -> None:
        self.db = db
        self.model = model

    def get_by_id(self, entity_id: UUID) -> ModelT | None:
        return self.db.get(self.model, entity_id)

    def _save(self, instance: ModelT) -> ModelT:
        self.db.add(instance)
        self.db.flush()
        self.db.refresh(instance)
        return instance

    def _apply_updates(self, instance: ModelT, **fields: object) -> ModelT:
        for field, value in fields.items():
            if not isinstance(value, _UnsetType):
                setattr(instance, field, value)
        return self._save(instance)

    def delete(self, instance: ModelT) -> None:
        self.db.delete(instance)
        self.db.flush()

    def delete_by_id(self, entity_id: UUID) -> bool:
        instance = self.get_by_id(entity_id)
        if instance is None:
            return False
        self.delete(instance)
        return True
