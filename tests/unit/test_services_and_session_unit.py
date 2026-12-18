from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from memory_ai.db import session as session_module


def test_get_db_closes_without_committing_on_success(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_db = MagicMock()
    monkeypatch.setattr(session_module, "SessionLocal", lambda: fake_db)

    gen = session_module.get_db()
    yielded = next(gen)
    assert yielded is fake_db

    with pytest.raises(StopIteration):
        next(gen)

    fake_db.commit.assert_not_called()
    fake_db.rollback.assert_not_called()
    fake_db.close.assert_called_once()


def test_get_db_rolls_back_and_closes_on_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake_db = MagicMock()
    monkeypatch.setattr(session_module, "SessionLocal", lambda: fake_db)

    gen = session_module.get_db()
    next(gen)

    with pytest.raises(RuntimeError, match="boom"):
        gen.throw(RuntimeError("boom"))

    fake_db.commit.assert_not_called()
    fake_db.rollback.assert_called_once()
    fake_db.close.assert_called_once()
