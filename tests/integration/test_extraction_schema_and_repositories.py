from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, date, datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from memory_ai.db.models import (
    ExtractedEntity,
    ExtractedFact,
    ExtractedRelationship,
    ExtractedTemporalMention,
    Passage,
    PassageExtractionMetadata,
)
from memory_ai.db.repositories import (
    DocumentRepository,
    ExtractedEntityRepository,
    ExtractedFactRepository,
    ExtractedRelationshipRepository,
    ExtractedTemporalMentionRepository,
    PassageExtractionMetadataRepository,
    PassageRepository,
    SemanticExtractionRunRepository,
    UserRepository,
)
from memory_ai.ingestion.hashing import hash_chunk_content


def _seed_user_doc_passage(db_session: Session) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    user = UserRepository(db_session).create(
        email=f"extract-{uuid.uuid4()}@example.com",
        display_name="Extractor Test",
    )
    raw = b"Ada Lovelace worked on the Analytical Engine in 1843."
    doc = DocumentRepository(db_session).create(
        user_id=user.id,
        source_type="txt",
        filename="ada.txt",
        mime_type="text/plain",
        file_size_bytes=len(raw),
        content_hash=hashlib.sha256(raw).hexdigest(),
        title="Ada Notes",
        raw_content=raw,
    )
    text = raw.decode("utf-8")
    passage = Passage(
        id=uuid.uuid4(),
        document_id=doc.id,
        chunk_index=0,
        page_number=None,
        filename="ada.txt",
        text=text,
        char_count=len(text),
        chunk_hash=hash_chunk_content(text),
    )
    PassageRepository(db_session).create_many([passage])
    return user.id, doc.id, passage.id


def test_semantic_extraction_run_and_child_repositories_crud_and_constraints(
    db_session: Session,
) -> None:
    user_id, doc_id, passage_id = _seed_user_doc_passage(db_session)
    run_repo = SemanticExtractionRunRepository(db_session)
    entity_repo = ExtractedEntityRepository(db_session)
    fact_repo = ExtractedFactRepository(db_session)
    rel_repo = ExtractedRelationshipRepository(db_session)
    temp_repo = ExtractedTemporalMentionRepository(db_session)
    meta_repo = PassageExtractionMetadataRepository(db_session)

    run = run_repo.create(
        user_id=user_id,
        document_id=doc_id,
        extractor_version="v1",
        model_name="qwen2.5:7b",
        source_hash="a" * 64,
    )
    assert run_repo.get_by_id_for_user(run.id, user_id) == run
    assert run_repo.get_by_id_for_user(run.id, uuid.uuid4()) is None
    assert (
        run_repo.get_by_document_version_model(doc_id, "v1", "qwen2.5:7b") == run
    )
    assert run_repo.list_by_document(doc_id, user_id) == [run]

    # Duplicate (document_id, extractor_version, model_name) is rejected.
    with pytest.raises(IntegrityError), db_session.begin_nested():
        run_repo.create(
            user_id=user_id,
            document_id=doc_id,
            extractor_version="v1",
            model_name="qwen2.5:7b",
        )

    # Invalid run status is rejected.
    with pytest.raises(IntegrityError), db_session.begin_nested():
        run_repo.create(
            user_id=user_id,
            document_id=doc_id,
            extractor_version="v2",
            model_name="qwen2.5:7b",
            status="unknown",
        )

    ada = ExtractedEntity(
        run_id=run.id,
        user_id=user_id,
        document_id=doc_id,
        source_passage_id=passage_id,
        name="Ada Lovelace",
        normalized_name="ada lovelace",
        entity_type="person",
        description="Mathematician",
        aliases=["Augusta Ada King"],
        confidence=0.95,
    )
    engine_ent = ExtractedEntity(
        run_id=run.id,
        user_id=user_id,
        document_id=doc_id,
        source_passage_id=passage_id,
        name="Analytical Engine",
        normalized_name="analytical engine",
        entity_type="system",
        aliases=[],
        confidence=0.9,
    )
    entity_repo.create_many([ada, engine_ent])
    assert entity_repo.count_by_run(run.id) == 2
    assert len(entity_repo.list_by_user(user_id, entity_type="person")) == 1

    fact = ExtractedFact(
        run_id=run.id,
        user_id=user_id,
        document_id=doc_id,
        source_passage_id=passage_id,
        subject="Ada Lovelace",
        predicate="worked_on",
        object_value="Analytical Engine",
        fact_type="historical",
        assertion_status="asserted",
        evidence="Ada Lovelace worked on the Analytical Engine in 1843.",
        confidence=0.92,
        valid_time_expression="1843",
        valid_from=date(1843, 1, 1),
        valid_until=date(1843, 12, 31),
        valid_time_precision="year",
        valid_time_resolution="resolved",
        fact_hash="b" * 64,
    )
    fact_repo.create_many([fact])
    assert fact_repo.list_by_document(doc_id, user_id) == [fact]
    assert fact_repo.list_by_user(user_id, fact_type="historical") == [fact]

    # valid_until < valid_from violates check_extracted_fact_valid_time.
    with pytest.raises(IntegrityError), db_session.begin_nested():
        fact_repo.create_many(
            [
                ExtractedFact(
                    run_id=run.id,
                    user_id=user_id,
                    document_id=doc_id,
                    source_passage_id=passage_id,
                    subject="Ada Lovelace",
                    predicate="invalid_range",
                    object_value="Test",
                    fact_type="historical",
                    assertion_status="asserted",
                    evidence="Bad dates",
                    confidence=0.5,
                    valid_from=date(1844, 1, 1),
                    valid_until=date(1843, 1, 1),
                    fact_hash="c" * 64,
                )
            ]
        )

    rel = ExtractedRelationship(
        run_id=run.id,
        user_id=user_id,
        document_id=doc_id,
        source_passage_id=passage_id,
        subject_entity_id=ada.id,
        object_entity_id=engine_ent.id,
        predicate="worked_on",
        assertion_status="asserted",
        evidence="Ada Lovelace worked on the Analytical Engine in 1843.",
        confidence=0.91,
        relationship_hash="d" * 64,
    )
    rel_repo.create_many([rel])
    assert rel_repo.list_by_run(run.id) == [rel]

    temporal = ExtractedTemporalMention(
        run_id=run.id,
        user_id=user_id,
        document_id=doc_id,
        source_passage_id=passage_id,
        expression="1843",
        event_description="Work on the Analytical Engine",
        start_date=date(1843, 1, 1),
        end_date=date(1843, 12, 31),
        precision="year",
        resolution="resolved",
        evidence="in 1843",
        confidence=0.95,
        temporal_hash="e" * 64,
    )
    temp_repo.create_many([temporal])
    assert temp_repo.list_by_run(run.id) == [temporal]

    meta = PassageExtractionMetadata(
        run_id=run.id,
        user_id=user_id,
        document_id=doc_id,
        source_passage_id=passage_id,
        topics=["computing history"],
        categories=["biography"],
        keywords=["Ada Lovelace", "Analytical Engine"],
        document_type="note",
        relevant_dates=["1843"],
        contextual_labels=["historical"],
    )
    meta_repo.create_many([meta])
    assert meta_repo.get_by_run_and_passage(run.id, passage_id) == meta

    updated_run = run_repo.update_progress(
        run,
        status="completed",
        entity_count=2,
        fact_count=1,
        relationship_count=1,
        temporal_count=1,
        metadata_count=1,
        completed_at=datetime.now(UTC),
    )
    assert updated_run.status == "completed"
    assert updated_run.entity_count == 2

    # Deleting the run cascades to all extracted child tables.
    run_repo.delete(updated_run)
    db_session.expire_all()
    assert entity_repo.count_by_run(run.id) == 0
    assert fact_repo.count_by_run(run.id) == 0
    assert rel_repo.count_by_run(run.id) == 0
    assert temp_repo.count_by_run(run.id) == 0
    assert meta_repo.count_by_run(run.id) == 0
