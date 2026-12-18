from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from memory_ai.db.repositories import (
    ConversationRepository,
    MemoryRepository,
    MemorySourceRepository,
    MessageRepository,
    UserRepository,
)


def test_user_repository_crud_and_unique_email_constraint(db_session: Session) -> None:
    repo = UserRepository(db_session)

    unique_email = f"alice-{uuid.uuid4()}@example.com"
    alice = repo.create(email=unique_email, display_name="Alice")
    assert alice.id is not None
    assert repo.get_by_id(alice.id) == alice
    assert repo.get_by_email(unique_email) == alice

    # Multiple anonymous users with email=None are permitted.
    anon_one = repo.create(display_name="Anon 1")
    anon_two = repo.create(display_name="Anon 2")
    assert anon_one.id != anon_two.id

    # Duplicate non-null email must violate unique index ix_users_email.
    with pytest.raises(IntegrityError), db_session.begin_nested():
        repo.create(email=unique_email, display_name="Duplicate Alice")

    updated = repo.update(alice, display_name=None)
    assert updated.email == unique_email
    assert updated.display_name is None

    listed = repo.list_users(limit=100, offset=0)
    listed_ids = {u.id for u in listed}
    assert {alice.id, anon_one.id, anon_two.id}.issubset(listed_ids)

    assert repo.delete_by_id(anon_one.id) is True
    assert repo.get_by_id(anon_one.id) is None
    assert repo.delete_by_id(uuid.uuid4()) is False


def test_conversation_repository_ownership_ordering_and_updates(db_session: Session) -> None:
    user_repo = UserRepository(db_session)
    conv_repo = ConversationRepository(db_session)

    owner = user_repo.create(email=f"owner-{uuid.uuid4()}@example.com")
    other = user_repo.create(email=f"other-{uuid.uuid4()}@example.com")

    first = conv_repo.create(user_id=owner.id, title="First")
    second = conv_repo.create(user_id=owner.id, title="Second")
    conv_repo.create(user_id=other.id, title="Other User Chat")

    assert conv_repo.get_by_id_for_user(first.id, owner.id) == first
    assert conv_repo.get_by_id_for_user(first.id, other.id) is None
    assert conv_repo.count_by_user(owner.id) == 2
    assert conv_repo.count_by_user(other.id) == 1

    conv_repo.touch(first)
    owner_chats = conv_repo.list_by_user(owner.id, limit=10, offset=0)
    assert [c.id for c in owner_chats] == [first.id, second.id]

    paginated = conv_repo.list_by_user(owner.id, limit=1, offset=1)
    assert [c.id for c in paginated] == [second.id]

    renamed = conv_repo.update_title(second, "Renamed Second")
    assert renamed.title == "Renamed Second"

    assert conv_repo.delete_by_id(second.id) is True
    assert conv_repo.count_by_user(owner.id) == 1


def test_message_repository_roles_ordering_and_recent_window(db_session: Session) -> None:
    user_repo = UserRepository(db_session)
    conv_repo = ConversationRepository(db_session)
    msg_repo = MessageRepository(db_session)

    user = user_repo.create(email=f"msg-user-{uuid.uuid4()}@example.com")
    conv = conv_repo.create(user_id=user.id, title="Message Test")

    t0 = datetime.now(UTC)
    m1 = msg_repo.create(
        conversation_id=conv.id,
        role="system",
        content="You are helpful.",
        created_at=t0,
    )
    m2 = msg_repo.create(
        conversation_id=conv.id,
        role="user",
        content="Hello",
        created_at=t0 + timedelta(seconds=1),
    )
    m3 = msg_repo.create(
        conversation_id=conv.id,
        role="assistant",
        content="Hi there!",
        created_at=t0 + timedelta(seconds=2),
    )
    m4 = msg_repo.create(
        conversation_id=conv.id,
        role="tool",
        content='{"ok": true}',
        created_at=t0 + timedelta(seconds=3),
    )

    with pytest.raises(IntegrityError), db_session.begin_nested():
        msg_repo.create(conversation_id=conv.id, role="invalid_role", content="Nope")

    assert msg_repo.count_by_conversation(conv.id) == 4

    asc = msg_repo.list_by_conversation(conv.id, ascending=True)
    assert [m.id for m in asc] == [m1.id, m2.id, m3.id, m4.id]

    desc_page = msg_repo.list_by_conversation(conv.id, limit=2, offset=1, ascending=False)
    assert [m.id for m in desc_page] == [m3.id, m2.id]

    recent = msg_repo.list_recent_by_conversation(conv.id, limit=2)
    assert [m.id for m in recent] == [m3.id, m4.id]

    msg_repo.delete(m4)
    assert msg_repo.count_by_conversation(conv.id) == 3


def test_memory_repository_filters_constraints_and_updates(db_session: Session) -> None:
    user_repo = UserRepository(db_session)
    mem_repo = MemoryRepository(db_session)

    user = user_repo.create(email=f"mem-user-{uuid.uuid4()}@example.com")
    other = user_repo.create(email=f"mem-other-{uuid.uuid4()}@example.com")

    now = datetime.now(UTC)
    m_sem = mem_repo.create(
        user_id=user.id,
        memory_type="semantic",
        content="Works in Python",
        confidence=0.9,
        valid_from=now,
        valid_until=now + timedelta(days=30),
    )
    m_epi = mem_repo.create(
        user_id=user.id,
        memory_type="episodic",
        content="Debugged Alembic migration",
        status="archived",
        confidence=0.4,
    )
    mem_repo.create(
        user_id=other.id,
        memory_type="semantic",
        content="Other user memory",
    )

    for invalid_conf in (-0.01, 1.01):
        with pytest.raises(IntegrityError), db_session.begin_nested():
            mem_repo.create(
                user_id=user.id,
                memory_type="semantic",
                content="Bad confidence",
                confidence=invalid_conf,
            )

    assert mem_repo.get_by_id_for_user(m_sem.id, user.id) == m_sem
    assert mem_repo.get_by_id_for_user(m_sem.id, other.id) is None

    assert mem_repo.count_by_user(user.id) == 2
    assert mem_repo.count_by_user(user.id, memory_type="semantic", status="active") == 1
    assert mem_repo.list_by_user(user.id, min_confidence=0.5) == [m_sem]
    assert mem_repo.list_by_user(user.id, status="archived") == [m_epi]

    updated = mem_repo.update(
        m_sem,
        content="Works in Python and FastAPI",
        confidence=0.95,
        valid_until=None,
    )
    assert updated.content == "Works in Python and FastAPI"
    assert updated.confidence == 0.95
    assert updated.valid_from == now
    assert updated.valid_until is None

    superseded = mem_repo.update_status(m_sem, "superseded")
    assert superseded.status == "superseded"


def test_memory_source_repository_and_referential_actions(db_session: Session) -> None:
    user_repo = UserRepository(db_session)
    conv_repo = ConversationRepository(db_session)
    msg_repo = MessageRepository(db_session)
    mem_repo = MemoryRepository(db_session)
    src_repo = MemorySourceRepository(db_session)

    user = user_repo.create(email=f"src-user-{uuid.uuid4()}@example.com")
    conv = conv_repo.create(user_id=user.id, title="Source Chat")
    msg = msg_repo.create(conversation_id=conv.id, role="user", content="I live in Pune.")
    mem = mem_repo.create(
        user_id=user.id,
        memory_type="semantic",
        content="User lives in Pune.",
    )

    t0 = datetime.now(UTC)
    msg_source = src_repo.create(
        memory_id=mem.id,
        message_id=msg.id,
        source_type="message",
        source_reference=f"conversation:{conv.id}",
        excerpt="I live in Pune.",
        source_metadata={"turn": 1},
        created_at=t0,
    )
    doc_source = src_repo.create(
        memory_id=mem.id,
        source_type="document",
        source_reference="profile.txt",
        excerpt="Location: Pune",
        source_metadata={"page": 1},
        created_at=t0 + timedelta(seconds=1),
    )

    assert [s.id for s in src_repo.list_by_memory(mem.id)] == [msg_source.id, doc_source.id]
    assert [s.id for s in src_repo.list_by_message(msg.id)] == [msg_source.id]

    # Deleting the message must SET NULL on memory_sources.message_id while keeping the source.
    msg_repo.delete(msg)
    db_session.expire_all()
    persisted_source = src_repo.get_by_id(msg_source.id)
    assert persisted_source is not None
    assert persisted_source.message_id is None

    # Deleting the memory must CASCADE delete its sources.
    mem_repo.delete(mem)
    db_session.expire_all()
    assert src_repo.get_by_id(msg_source.id) is None
    assert src_repo.get_by_id(doc_source.id) is None


def test_user_delete_cascades_to_conversations_messages_memories_and_sources(
    db_session: Session,
) -> None:
    user_repo = UserRepository(db_session)
    conv_repo = ConversationRepository(db_session)
    msg_repo = MessageRepository(db_session)
    mem_repo = MemoryRepository(db_session)
    src_repo = MemorySourceRepository(db_session)

    user = user_repo.create(email=f"cascade-{uuid.uuid4()}@example.com")
    conv = conv_repo.create(user_id=user.id, title="Cascade")
    msg = msg_repo.create(conversation_id=conv.id, role="user", content="Remember this")
    mem = mem_repo.create(user_id=user.id, memory_type="episodic", content="Cascade check")
    src = src_repo.create(memory_id=mem.id, message_id=msg.id, source_type="message")

    user_repo.delete(user)
    db_session.expire_all()

    assert user_repo.get_by_id(user.id) is None
    assert conv_repo.get_by_id(conv.id) is None
    assert msg_repo.get_by_id(msg.id) is None
    assert mem_repo.get_by_id(mem.id) is None
    assert src_repo.get_by_id(src.id) is None


def test_repository_writes_stay_uncommitted_until_caller_commits(db_session: Session) -> None:
    user_repo = UserRepository(db_session)
    created = user_repo.create(email=f"uncommitted-{uuid.uuid4()}@example.com")

    # A separate connection must not see flushed-but-uncommitted rows.
    from memory_ai.db.session import SessionLocal

    with SessionLocal() as other_session:
        other_repo = UserRepository(other_session)
        assert other_repo.get_by_id(created.id) is None
