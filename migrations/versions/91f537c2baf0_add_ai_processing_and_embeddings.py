"""add document processing state and persisted embeddings

Revision ID: 91f537c2baf0
Revises: d4bf7d24ba93
Create Date: 2026-12-21

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "91f537c2baf0"
down_revision: str | Sequence[str] | None = "d4bf7d24ba93"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column("raw_content", sa.LargeBinary(), nullable=True),
    )
    op.add_column(
        "documents",
        sa.Column(
            "processing_status",
            sa.String(length=20),
            server_default="uploaded",
            nullable=False,
        ),
    )
    op.add_column(
        "documents",
        sa.Column(
            "extracted_characters",
            sa.Integer(),
            server_default="0",
            nullable=False,
        ),
    )
    op.add_column(
        "documents",
        sa.Column("chunk_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column(
        "documents",
        sa.Column("embedding_count", sa.Integer(), server_default="0", nullable=False),
    )
    op.add_column("documents", sa.Column("processing_error", sa.Text(), nullable=True))
    op.add_column(
        "documents",
        sa.Column("processing_started_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "documents",
        sa.Column("processing_completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "ix_documents_processing_status",
        "documents",
        ["processing_status"],
    )
    op.create_index(
        "ix_documents_user_processing_status",
        "documents",
        ["user_id", "processing_status"],
    )
    op.execute(
        """
        UPDATE documents
        SET processing_status = 'failed',
            chunk_count = (
                SELECT count(*) FROM passages
                WHERE passages.document_id = documents.id
            ),
            processing_error = 'This document predates semantic indexing. Retry processing to enable retrieval.'
        """
    )

    op.add_column("passages", sa.Column("embedding", sa.JSON(), nullable=True))
    op.add_column(
        "passages",
        sa.Column("embedding_model", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "passages",
        sa.Column("embedding_dimension", sa.Integer(), nullable=True),
    )
    op.create_index(
        "ix_passages_embedding_model",
        "passages",
        ["embedding_model"],
    )
    op.add_column("messages", sa.Column("sources", sa.JSON(), nullable=True))
    op.add_column("messages", sa.Column("request_id", sa.Uuid(), nullable=True))
    op.create_unique_constraint(
        "uq_messages_conversation_request_role",
        "messages",
        ["conversation_id", "request_id", "role"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_messages_conversation_request_role",
        "messages",
        type_="unique",
    )
    op.drop_column("messages", "request_id")
    op.drop_column("messages", "sources")
    op.drop_index("ix_passages_embedding_model", table_name="passages")
    op.drop_column("passages", "embedding_dimension")
    op.drop_column("passages", "embedding_model")
    op.drop_column("passages", "embedding")
    op.drop_index("ix_documents_user_processing_status", table_name="documents")
    op.drop_index("ix_documents_processing_status", table_name="documents")
    op.drop_column("documents", "processing_completed_at")
    op.drop_column("documents", "processing_started_at")
    op.drop_column("documents", "processing_error")
    op.drop_column("documents", "embedding_count")
    op.drop_column("documents", "chunk_count")
    op.drop_column("documents", "extracted_characters")
    op.drop_column("documents", "processing_status")
    op.drop_column("documents", "raw_content")
