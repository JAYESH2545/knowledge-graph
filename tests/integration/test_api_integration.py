from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from memory_ai.api.routes.messages import get_assistant_service
from memory_ai.db.repositories import ConversationRepository, MessageRepository
from memory_ai.main import app
from memory_ai.schemas.conversation import ConversationCreate
from memory_ai.schemas.message import MessageCreate
from memory_ai.schemas.user import UserCreate
from memory_ai.services import ConversationService, MessageService, UserService


def test_docs_and_openapi_expose_all_endpoints(client: TestClient) -> None:
    docs_response = client.get("/docs")
    assert docs_response.status_code == 200

    openapi_response = client.get("/openapi.json")
    assert openapi_response.status_code == 200
    paths = openapi_response.json()["paths"]

    expected_paths = {
        "/",
        "/health",
        "/database/health",
        "/users",
        "/users/{user_id}",
        "/users/{user_id}/conversations",
        "/users/{user_id}/conversations/{conversation_id}",
        "/users/{user_id}/conversations/{conversation_id}/messages",
    }
    assert expected_paths.issubset(paths.keys())


def test_user_creation_retrieval_and_duplicate_email(client: TestClient) -> None:
    email = f"api-user-{uuid.uuid4()}@example.com"
    create_resp = client.post(
        "/users",
        json={"email": f"  {email}  ", "display_name": "  Ada Lovelace  "},
    )
    assert create_resp.status_code == 201
    user_data = create_resp.json()
    assert user_data["email"] == email
    assert user_data["display_name"] == "Ada Lovelace"
    user_id = user_data["id"]

    get_resp = client.get(f"/users/{user_id}")
    assert get_resp.status_code == 200
    assert get_resp.json() == user_data

    # Anonymous user creation without email is supported.
    anon_resp = client.post("/users", json={})
    assert anon_resp.status_code == 201
    assert anon_resp.json()["email"] is None

    # Duplicate email returns 409 Conflict.
    dup_resp = client.post("/users", json={"email": email})
    assert dup_resp.status_code == 409

    # Missing user returns 404.
    missing_resp = client.get(f"/users/{uuid.uuid4()}")
    assert missing_resp.status_code == 404


def test_conversation_crud_and_pagination(client: TestClient) -> None:
    user_resp = client.post(
        "/users",
        json={"email": f"conv-owner-{uuid.uuid4()}@example.com"},
    )
    user_id = user_resp.json()["id"]

    created_ids: list[str] = []
    for idx in range(3):
        resp = client.post(
            f"/users/{user_id}/conversations",
            json={"title": f"Chat {idx + 1}"},
        )
        assert resp.status_code == 201
        created_ids.append(resp.json()["id"])

    # Touch the first conversation by updating its title so it moves to the top.
    patch_resp = client.patch(
        f"/users/{user_id}/conversations/{created_ids[0]}",
        json={"title": "Updated Chat 1"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["title"] == "Updated Chat 1"

    # Empty PATCH preserves existing title.
    noop_patch = client.patch(
        f"/users/{user_id}/conversations/{created_ids[0]}",
        json={},
    )
    assert noop_patch.status_code == 200
    assert noop_patch.json()["title"] == "Updated Chat 1"

    page_one = client.get(f"/users/{user_id}/conversations?limit=2&offset=0")
    assert page_one.status_code == 200
    p1_data = page_one.json()
    assert p1_data["total"] == 3
    assert p1_data["limit"] == 2
    assert p1_data["offset"] == 0
    assert len(p1_data["items"]) == 2
    assert p1_data["items"][0]["id"] == created_ids[0]

    page_two = client.get(f"/users/{user_id}/conversations?limit=2&offset=2")
    assert page_two.status_code == 200
    assert len(page_two.json()["items"]) == 1

    get_one = client.get(f"/users/{user_id}/conversations/{created_ids[1]}")
    assert get_one.status_code == 200
    assert get_one.json()["title"] == "Chat 2"

    del_resp = client.delete(f"/users/{user_id}/conversations/{created_ids[1]}")
    assert del_resp.status_code == 204

    after_del = client.get(f"/users/{user_id}/conversations/{created_ids[1]}")
    assert after_del.status_code == 404


def test_message_creation_and_history_pagination(client: TestClient) -> None:
    user_id = client.post("/users", json={}).json()["id"]
    conv_resp = client.post(
        f"/users/{user_id}/conversations",
        json={"title": "History Chat"},
    )
    conv_id = conv_resp.json()["id"]
    initial_updated_at = conv_resp.json()["updated_at"]

    m1 = client.post(
        f"/users/{user_id}/conversations/{conv_id}/messages",
        json={"role": "user", "content": "Hello"},
    )
    m2 = client.post(
        f"/users/{user_id}/conversations/{conv_id}/messages",
        json={"role": "assistant", "content": "Hi! How can I help?"},
    )
    m3 = client.post(
        f"/users/{user_id}/conversations/{conv_id}/messages",
        json={"role": "user", "content": "Remember my favorite color is teal."},
    )
    assert m1.status_code == 201
    assert m2.status_code == 201
    assert m3.status_code == 201

    conv_after = client.get(f"/users/{user_id}/conversations/{conv_id}").json()
    assert conv_after["updated_at"] >= initial_updated_at

    asc_page = client.get(
        f"/users/{user_id}/conversations/{conv_id}/messages?limit=2&offset=0&order=asc"
    )
    assert asc_page.status_code == 200
    asc_data = asc_page.json()
    assert asc_data["total"] == 3
    assert [item["content"] for item in asc_data["items"]] == [
        "Hello",
        "Hi! How can I help?",
    ]

    desc_page = client.get(
        f"/users/{user_id}/conversations/{conv_id}/messages?limit=2&offset=0&order=desc"
    )
    assert desc_page.status_code == 200
    assert [item["content"] for item in desc_page.json()["items"]] == [
        "Remember my favorite color is teal.",
        "Hi! How can I help?",
    ]


def test_cross_user_access_prevention_and_missing_resources(client: TestClient) -> None:
    user_a = client.post("/users", json={}).json()["id"]
    user_b = client.post("/users", json={}).json()["id"]
    conv_a = client.post(
        f"/users/{user_a}/conversations",
        json={"title": "Private A"},
    ).json()["id"]

    # User B cannot read, modify, delete, or message User A's conversation.
    assert client.get(f"/users/{user_b}/conversations/{conv_a}").status_code == 404
    assert (
        client.patch(
            f"/users/{user_b}/conversations/{conv_a}",
            json={"title": "Hijacked"},
        ).status_code
        == 404
    )
    assert client.delete(f"/users/{user_b}/conversations/{conv_a}").status_code == 404
    assert (
        client.post(
            f"/users/{user_b}/conversations/{conv_a}/messages",
            json={"role": "user", "content": "Sneaky"},
        ).status_code
        == 404
    )
    assert (
        client.get(f"/users/{user_b}/conversations/{conv_a}/messages").status_code
        == 404
    )

    # Missing user returns 404 on nested routes too.
    missing_user = str(uuid.uuid4())
    assert (
        client.post(f"/users/{missing_user}/conversations", json={}).status_code == 404
    )
    assert client.get(f"/users/{missing_user}/conversations").status_code == 404


def test_invalid_request_payloads_return_422(client: TestClient) -> None:
    user_id = client.post("/users", json={}).json()["id"]
    conv_id = client.post(f"/users/{user_id}/conversations", json={}).json()["id"]

    assert client.post("/users", json={"email": "not-an-email"}).status_code == 422
    assert client.post("/users", json={"display_name": "   "}).status_code == 422
    assert client.get("/users/not-a-uuid").status_code == 422

    assert (
        client.post(f"/users/{user_id}/conversations", json={"title": "   "}).status_code
        == 422
    )
    assert client.get(f"/users/{user_id}/conversations?limit=0").status_code == 422
    assert client.get(f"/users/{user_id}/conversations?offset=-1").status_code == 422

    assert (
        client.post(
            f"/users/{user_id}/conversations/{conv_id}/messages",
            json={"role": "invalid", "content": "Hello"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/users/{user_id}/conversations/{conv_id}/messages",
            json={"role": "user", "content": "   "},
        ).status_code
        == 422
    )


def test_service_rolls_back_partial_transaction_on_failure(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user = UserService(db_session).create_user(UserCreate())
    conversation = ConversationService(db_session).create_conversation(
        user.id,
        ConversationCreate(title="Atomic Test"),
    )

    msg_service = MessageService(db_session)

    def fail_touch(_self: object, _conversation: object) -> None:
        raise RuntimeError("Simulated failure after message flush")

    monkeypatch.setattr(ConversationRepository, "touch", fail_touch)

    with pytest.raises(RuntimeError, match="Simulated failure"):
        msg_service.create_message(
            user.id,
            conversation.id,
            MessageCreate(role="user", content="Should roll back"),
        )

    assert MessageRepository(db_session).count_by_conversation(conversation.id) == 0


def test_unexpected_api_errors_do_not_expose_debug_tracebacks(
    db_session: Session,
) -> None:
    user = UserService(db_session).create_user(UserCreate())
    conversation = ConversationService(db_session).create_conversation(
        user.id,
        ConversationCreate(),
    )

    class BrokenAssistant:
        def respond(self, *_args: object, **_kwargs: object) -> None:
            raise RuntimeError("private database connection detail")

    app.dependency_overrides[get_assistant_service] = lambda: BrokenAssistant()
    try:
        with TestClient(app, raise_server_exceptions=False) as safe_client:
            response = safe_client.post(
                f"/users/{user.id}/conversations/{conversation.id}/messages/responses",
                json={"content": "Trigger safe error handling."},
            )
    finally:
        app.dependency_overrides.pop(get_assistant_service, None)

    assert response.status_code == 500
    assert response.json() == {"detail": "An unexpected server error occurred."}
    assert "private database connection detail" not in response.text
    assert "Traceback" not in response.text
