"""deduplicate documents and passages without deleting existing sources

Revision ID: b273bc5f206a
Revises: 91f537c2baf0
Create Date: 2026-12-21

"""
from __future__ import annotations

import hashlib
import json
import unicodedata
from collections import defaultdict
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b273bc5f206a"
down_revision: str | Sequence[str] | None = "91f537c2baf0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _chunk_hash(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value)
    normalized = " ".join(normalized.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def _append_duplicate_occurrence(
    metadata: dict[str, object] | None,
    duplicate: dict[str, object],
) -> dict[str, object]:
    merged = dict(metadata or {})
    occurrences = list(merged.get("duplicate_occurrences", []))
    occurrences.append(
        {
            "chunk_index": duplicate["chunk_index"],
            "page_number": duplicate["page_number"],
            "filename": duplicate["filename"],
            "metadata": duplicate["passage_metadata"] or {},
        }
    )
    merged["duplicate_occurrences"] = occurrences
    return merged


def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column(
            "duplicate_of_id",
            sa.Uuid(),
            sa.ForeignKey("documents.id", ondelete="RESTRICT"),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_documents_duplicate_of_id",
        "documents",
        ["duplicate_of_id"],
    )
    op.add_column("passages", sa.Column("chunk_hash", sa.String(64), nullable=True))
    op.add_column(
        "passages",
        sa.Column(
            "duplicate_of_id",
            sa.Uuid(),
            sa.ForeignKey("passages.id", ondelete="RESTRICT"),
            nullable=True,
        ),
    )
    op.create_index(
        "ix_passages_duplicate_of_id",
        "passages",
        ["duplicate_of_id"],
    )

    connection = op.get_bind()

    # Existing rows already carry content_hash. Recompute it from retained source
    # bytes where available; leave records with unavailable files untouched.
    documents_with_bytes = connection.execute(
        sa.text("SELECT id, raw_content FROM documents WHERE raw_content IS NOT NULL")
    ).mappings()
    for row in documents_with_bytes:
        content_hash = hashlib.sha256(bytes(row["raw_content"])).hexdigest()
        connection.execute(
            sa.text("UPDATE documents SET content_hash = :content_hash WHERE id = :id"),
            {"id": row["id"], "content_hash": content_hash},
        )

    passage_groups: dict[tuple[object, str], list[dict[str, object]]] = defaultdict(list)
    passage_rows = connection.execute(
        sa.text(
            """
            SELECT id, document_id, chunk_index, page_number, filename,
                   passage_metadata, embedding, chunk_hash, text
            FROM passages
            ORDER BY document_id, chunk_index, id
            """
        )
    ).mappings()
    for row in passage_rows:
        chunk_hash = _chunk_hash(row["text"])
        connection.execute(
            sa.text("UPDATE passages SET chunk_hash = :chunk_hash WHERE id = :id"),
            {"id": row["id"], "chunk_hash": chunk_hash},
        )
        passage_groups[(row["document_id"], chunk_hash)].append(
            {
                **dict(row),
                "chunk_hash": chunk_hash,
            }
        )

    for rows in passage_groups.values():
        if len(rows) < 2:
            continue
        canonical = min(
            rows,
            key=lambda row: (
                row["embedding"] is None,
                row["chunk_index"],
                str(row["id"]),
            ),
        )
        canonical_metadata = dict(canonical["passage_metadata"] or {})
        for duplicate in rows:
            if duplicate["id"] == canonical["id"]:
                continue
            connection.execute(
                sa.text(
                    "UPDATE passages SET duplicate_of_id = :canonical_id WHERE id = :id"
                ),
                {"canonical_id": canonical["id"], "id": duplicate["id"]},
            )
            canonical_metadata = _append_duplicate_occurrence(
                canonical_metadata,
                duplicate,
            )
        connection.execute(
            sa.text(
                "UPDATE passages SET passage_metadata = CAST(:metadata AS JSON) WHERE id = :id"
            ),
            {
                "id": canonical["id"],
                "metadata": json.dumps(canonical_metadata),
            },
        )

    op.alter_column("passages", "chunk_hash", nullable=False)

    # Keep every duplicate document and passage row for existing source references;
    # only mark later, lower-quality rows as aliases of a canonical record.
    document_rows = connection.execute(
        sa.text(
            """
            SELECT d.id, d.user_id, d.content_hash, d.processing_status,
                   d.processing_started_at, d.processing_completed_at,
                   d.chunk_count, d.embedding_count,
                   (d.raw_content IS NOT NULL) AS has_source_bytes,
                   d.created_at,
                   count(p.id) FILTER (WHERE p.duplicate_of_id IS NULL) AS passage_count,
                   count(p.id) FILTER (
                       WHERE p.duplicate_of_id IS NULL AND p.embedding IS NOT NULL
                   ) AS embedded_count
            FROM documents AS d
            LEFT JOIN passages AS p ON p.document_id = d.id
            GROUP BY d.id
            ORDER BY d.created_at, d.id
            """
        )
    ).mappings()
    document_groups: dict[tuple[object, str], list[dict[str, object]]] = defaultdict(list)
    for row in document_rows:
        document_groups[(row["user_id"], row["content_hash"])].append(dict(row))

    active_states = {"extracting", "chunking", "embedding", "indexing"}
    for rows in document_groups.values():
        if len(rows) < 2:
            continue

        def rank(row: dict[str, object]) -> tuple[object, ...]:
            chunks = int(row["passage_count"] or 0)
            embeddings = int(row["embedded_count"] or 0)
            status = row["processing_status"]
            return (
                not (status == "completed" and chunks > 0 and embeddings == chunks),
                -embeddings,
                not (
                    status in active_states
                    and row["processing_started_at"] is not None
                ),
                not bool(row["has_source_bytes"]),
                -chunks,
                -int(row["chunk_count"] or 0),
                row["created_at"],
                str(row["id"]),
            )

        canonical = min(rows, key=rank)
        for duplicate in rows:
            if duplicate["id"] == canonical["id"]:
                continue
            connection.execute(
                sa.text(
                    "UPDATE documents SET duplicate_of_id = :canonical_id WHERE id = :id"
                ),
                {"canonical_id": canonical["id"], "id": duplicate["id"]},
            )

    connection.execute(
        sa.text(
            """
            UPDATE documents
            SET processing_status = 'failed',
                processing_error = coalesce(
                    processing_error,
                    'Processing was not started. Retry this document explicitly.'
                ),
                processing_completed_at = coalesce(processing_completed_at, now())
            WHERE processing_status = 'uploaded'
              AND processing_started_at IS NULL
            """
        )
    )
    connection.execute(
        sa.text(
            """
            UPDATE documents AS d
            SET chunk_count = (
                    SELECT count(*) FROM passages AS p
                    WHERE p.document_id = d.id AND p.duplicate_of_id IS NULL
                ),
                embedding_count = (
                    SELECT count(*) FROM passages AS p
                    WHERE p.document_id = d.id
                      AND p.duplicate_of_id IS NULL
                      AND p.embedding IS NOT NULL
                )
            """
        )
    )

    op.create_index(
        "uq_documents_user_content_hash_canonical",
        "documents",
        ["user_id", "content_hash"],
        unique=True,
        postgresql_where=sa.text("duplicate_of_id IS NULL"),
        sqlite_where=sa.text("duplicate_of_id IS NULL"),
    )
    op.create_index(
        "uq_passages_document_chunk_hash_canonical",
        "passages",
        ["document_id", "chunk_hash"],
        unique=True,
        postgresql_where=sa.text("duplicate_of_id IS NULL"),
        sqlite_where=sa.text("duplicate_of_id IS NULL"),
    )
    connection.execute(
        sa.text(
            """
            UPDATE documents
            SET processing_status = 'failed',
                processing_error = coalesce(
                    processing_error,
                    'Stored embeddings are incomplete; retry processing before search.'
                ),
                processing_completed_at = coalesce(processing_completed_at, now())
            WHERE processing_status = 'completed'
              AND (chunk_count = 0 OR embedding_count <> chunk_count)
            """
        )
    )


def downgrade() -> None:
    op.drop_index(
        "uq_passages_document_chunk_hash_canonical",
        table_name="passages",
    )
    op.drop_index(
        "uq_documents_user_content_hash_canonical",
        table_name="documents",
    )
    op.drop_index("ix_passages_duplicate_of_id", table_name="passages")
    op.drop_index("ix_documents_duplicate_of_id", table_name="documents")
    op.drop_column("passages", "duplicate_of_id")
    op.drop_column("passages", "chunk_hash")
    op.drop_column("documents", "duplicate_of_id")
