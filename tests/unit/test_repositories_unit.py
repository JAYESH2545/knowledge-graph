from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

from memory_ai.db.models.memory import Memory
from memory_ai.db.models.user import User
from memory_ai.db.repositories import (
    ConversationRepository,
    MemoryRepository,
    MemorySourceRepository,
    MessageRepository,
    UserRepository,
)


def _mock_session() -> MagicMock:
    session = MagicMock()
    session.scalars.return_value = []
    session.scalar.return_value = None
    return session


def test_repositories_never_commit_on_write_operations() -> None:
    session = _mock_session()
    user_id = uuid.uuid4()
    conv_id = uuid.uuid4()
    mem_id = uuid.uuid4()

    UserRepository(session).create(email="unit@example.com", display_name="Unit")
    ConversationRepository(session).create(user_id=user_id, title="Chat")
    MessageRepository(session).create(conversation_id=conv_id, role="user", content="Hi")
    MemoryRepository(session).create(
        user_id=user_id,
        memory_type="semantic",
        content="Prefers concise answers",
    )
    MemorySourceRepository(session).create(memory_id=mem_id, source_type="message")

    assert session.flush.call_count == 5
    assert session.refresh.call_count == 5
    session.commit.assert_not_called()


def test_delete_by_id_returns_false_when_missing_and_true_when_found() -> None:
    session = _mock_session()
    repo = UserRepository(session)
    missing_id = uuid.uuid4()
    session.get.return_value = None

    assert repo.delete_by_id(missing_id) is False
    session.delete.assert_not_called()

    existing = User(id=uuid.uuid4(), email="found@example.com", display_name="Found")
    session.get.return_value = existing

    assert repo.delete_by_id(existing.id) is True
    session.delete.assert_called_once_with(existing)
    session.flush.assert_called_once()
    session.commit.assert_not_called()


def test_message_list_recent_with_non_positive_limit_returns_empty() -> None:
    session = _mock_session()
    repo = MessageRepository(session)

    assert repo.list_recent_by_conversation(uuid.uuid4(), limit=0) == []
    assert repo.list_recent_by_conversation(uuid.uuid4(), limit=-5) == []
    session.scalars.assert_not_called()


def test_user_update_respects_unset_vs_none() -> None:
    session = _mock_session()
    repo = UserRepository(session)
    user = User(id=uuid.uuid4(), email="keep@example.com", display_name="Old Name")

    repo.update(user, display_name=None)

    assert user.email == "keep@example.com"
    assert user.display_name is None
    session.flush.assert_called_once()
    session.commit.assert_not_called()


def test_memory_update_respects_unset_vs_none() -> None:
    session = _mock_session()
    repo = MemoryRepository(session)
    now = datetime.now(UTC)
    memory = Memory(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        memory_type="episodic",
        content="Original",
        status="active",
        confidence=0.8,
        valid_from=now,
        valid_until=now,
    )

    repo.update(memory, content="Updated", valid_until=None)

    assert memory.memory_type == "episodic"
    assert memory.content == "Updated"
    assert memory.confidence == 0.8
    assert memory.valid_from == now
    assert memory.valid_until is None
    session.flush.assert_called_once()
    session.commit.assert_not_called()
