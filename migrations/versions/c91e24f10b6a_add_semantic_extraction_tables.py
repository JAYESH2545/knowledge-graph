"""add semantic extraction tables

Revision ID: c91e24f10b6a
Revises: 4c82a1d1b3e7
Create Date: 2026-12-23 13:35:00.000000

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c91e24f10b6a"
down_revision: str | Sequence[str] | None = "4c82a1d1b3e7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "users",
        sa.Column("access_token_hash", sa.String(length=64), nullable=True),
    )
    op.create_index(
        "uq_users_access_token_hash",
        "users",
        ["access_token_hash"],
        unique=True,
        postgresql_where=sa.text("access_token_hash IS NOT NULL"),
        sqlite_where=sa.text("access_token_hash IS NOT NULL"),
    )

    op.create_table(
        "semantic_extraction_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("extractor_version", sa.String(length=32), nullable=False),
        sa.Column("model_name", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("entity_count", sa.Integer(), nullable=False),
        sa.Column("fact_count", sa.Integer(), nullable=False),
        sa.Column("relationship_count", sa.Integer(), nullable=False),
        sa.Column("temporal_count", sa.Integer(), nullable=False),
        sa.Column("metadata_count", sa.Integer(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("source_hash", sa.String(length=64), nullable=True),
        sa.CheckConstraint(
            "status IN ('processing', 'completed', 'failed')",
            name="check_semantic_run_status",
        ),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "document_id",
            "extractor_version",
            "model_name",
            name="uq_semantic_run_document_version_model",
        ),
    )
    op.create_index(
        "ix_semantic_extraction_runs_document_id",
        "semantic_extraction_runs",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_semantic_extraction_runs_user_id",
        "semantic_extraction_runs",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_semantic_runs_user_document_created",
        "semantic_extraction_runs",
        ["user_id", "document_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "extracted_entities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("source_passage_id", sa.Uuid(), nullable=False),
        sa.Column(
            "extracted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("normalized_name", sa.String(length=255), nullable=False),
        sa.Column("entity_type", sa.String(length=30), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("aliases", sa.JSON(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="check_extracted_entity_confidence",
        ),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["semantic_extraction_runs.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_passage_id"],
            ["passages.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "id",
            "run_id",
            "user_id",
            "document_id",
            "source_passage_id",
            name="uq_extracted_entity_relationship_target",
        ),
        sa.UniqueConstraint(
            "run_id",
            "source_passage_id",
            "normalized_name",
            "entity_type",
            name="uq_extracted_entity_source_key",
        ),
    )
    op.create_index(
        "ix_extracted_entities_document_id",
        "extracted_entities",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_entities_run_id",
        "extracted_entities",
        ["run_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_entities_source_passage_id",
        "extracted_entities",
        ["source_passage_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_entities_user_id",
        "extracted_entities",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_entities_user_type",
        "extracted_entities",
        ["user_id", "entity_type"],
        unique=False,
    )

    op.create_table(
        "extracted_facts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("source_passage_id", sa.Uuid(), nullable=False),
        sa.Column(
            "extracted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("subject", sa.String(length=255), nullable=False),
        sa.Column("predicate", sa.String(length=150), nullable=False),
        sa.Column("object_value", sa.String(length=1000), nullable=False),
        sa.Column("fact_type", sa.String(length=30), nullable=False),
        sa.Column("assertion_status", sa.String(length=20), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("valid_time_expression", sa.String(length=500), nullable=True),
        sa.Column("valid_from", sa.Date(), nullable=True),
        sa.Column("valid_until", sa.Date(), nullable=True),
        sa.Column("valid_time_precision", sa.String(length=20), nullable=True),
        sa.Column("valid_time_resolution", sa.String(length=20), nullable=True),
        sa.Column("fact_hash", sa.String(length=64), nullable=False),
        sa.CheckConstraint(
            "assertion_status IN ('asserted', 'reported', 'uncertain')",
            name="check_extracted_fact_assertion_status",
        ),
        sa.CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="check_extracted_fact_confidence",
        ),
        sa.CheckConstraint(
            "valid_until IS NULL OR valid_from IS NULL OR valid_until >= valid_from",
            name="check_extracted_fact_valid_time",
        ),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["semantic_extraction_runs.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_passage_id"],
            ["passages.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "run_id",
            "source_passage_id",
            "fact_hash",
            name="uq_extracted_fact_source_hash",
        ),
    )
    op.create_index(
        "ix_extracted_facts_document_id",
        "extracted_facts",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_facts_run_id",
        "extracted_facts",
        ["run_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_facts_source_passage_id",
        "extracted_facts",
        ["source_passage_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_facts_user_document",
        "extracted_facts",
        ["user_id", "document_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_facts_user_id",
        "extracted_facts",
        ["user_id"],
        unique=False,
    )

    op.create_table(
        "extracted_relationships",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("source_passage_id", sa.Uuid(), nullable=False),
        sa.Column(
            "extracted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("subject_entity_id", sa.Uuid(), nullable=False),
        sa.Column("object_entity_id", sa.Uuid(), nullable=False),
        sa.Column("predicate", sa.String(length=150), nullable=False),
        sa.Column("assertion_status", sa.String(length=20), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("relationship_hash", sa.String(length=64), nullable=False),
        sa.CheckConstraint(
            "assertion_status IN ('asserted', 'reported', 'uncertain')",
            name="check_extracted_relationship_assertion_status",
        ),
        sa.CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="check_extracted_relationship_confidence",
        ),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["object_entity_id"],
            ["extracted_entities.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["semantic_extraction_runs.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_passage_id"],
            ["passages.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["subject_entity_id"],
            ["extracted_entities.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "run_id",
            "source_passage_id",
            "relationship_hash",
            name="uq_extracted_relationship_source_hash",
        ),
    )
    op.create_index(
        "ix_extracted_relationships_document_id",
        "extracted_relationships",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_relationships_run_id",
        "extracted_relationships",
        ["run_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_relationships_source_passage_id",
        "extracted_relationships",
        ["source_passage_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_relationships_user_document",
        "extracted_relationships",
        ["user_id", "document_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_relationships_user_id",
        "extracted_relationships",
        ["user_id"],
        unique=False,
    )

    op.create_table(
        "extracted_temporal_mentions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("source_passage_id", sa.Uuid(), nullable=False),
        sa.Column(
            "extracted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expression", sa.String(length=500), nullable=False),
        sa.Column("event_description", sa.Text(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("precision", sa.String(length=20), nullable=False),
        sa.Column("resolution", sa.String(length=20), nullable=False),
        sa.Column("evidence", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("temporal_hash", sa.String(length=64), nullable=False),
        sa.CheckConstraint(
            "confidence >= 0 AND confidence <= 1",
            name="check_extracted_temporal_confidence",
        ),
        sa.CheckConstraint(
            "end_date IS NULL OR start_date IS NULL OR end_date >= start_date",
            name="check_extracted_temporal_date_range",
        ),
        sa.CheckConstraint(
            "resolution IN ('resolved', 'unresolved', 'unknown')",
            name="check_extracted_temporal_resolution",
        ),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["semantic_extraction_runs.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_passage_id"],
            ["passages.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "run_id",
            "source_passage_id",
            "temporal_hash",
            name="uq_extracted_temporal_source_hash",
        ),
    )
    op.create_index(
        "ix_extracted_temporal_mentions_document_id",
        "extracted_temporal_mentions",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_temporal_mentions_run_id",
        "extracted_temporal_mentions",
        ["run_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_temporal_mentions_source_passage_id",
        "extracted_temporal_mentions",
        ["source_passage_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_temporal_mentions_user_id",
        "extracted_temporal_mentions",
        ["user_id"],
        unique=False,
    )
    op.create_index(
        "ix_extracted_temporal_user_document",
        "extracted_temporal_mentions",
        ["user_id", "document_id"],
        unique=False,
    )

    op.create_table(
        "passage_extraction_metadata",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("source_passage_id", sa.Uuid(), nullable=False),
        sa.Column(
            "extracted_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("topics", sa.JSON(), nullable=False),
        sa.Column("categories", sa.JSON(), nullable=False),
        sa.Column("keywords", sa.JSON(), nullable=False),
        sa.Column("document_type", sa.String(length=100), nullable=True),
        sa.Column("relevant_dates", sa.JSON(), nullable=False),
        sa.Column("contextual_labels", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["semantic_extraction_runs.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["source_passage_id"],
            ["passages.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "run_id",
            "source_passage_id",
            name="uq_passage_extraction_metadata_source",
        ),
    )
    op.create_index(
        "ix_passage_extraction_metadata_document_id",
        "passage_extraction_metadata",
        ["document_id"],
        unique=False,
    )
    op.create_index(
        "ix_passage_extraction_metadata_run_id",
        "passage_extraction_metadata",
        ["run_id"],
        unique=False,
    )
    op.create_index(
        "ix_passage_extraction_metadata_source_passage_id",
        "passage_extraction_metadata",
        ["source_passage_id"],
        unique=False,
    )
    op.create_index(
        "ix_passage_extraction_metadata_user_document",
        "passage_extraction_metadata",
        ["user_id", "document_id"],
        unique=False,
    )
    op.create_index(
        "ix_passage_extraction_metadata_user_id",
        "passage_extraction_metadata",
        ["user_id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(
        "ix_passage_extraction_metadata_user_id",
        table_name="passage_extraction_metadata",
    )
    op.drop_index(
        "ix_passage_extraction_metadata_user_document",
        table_name="passage_extraction_metadata",
    )
    op.drop_index(
        "ix_passage_extraction_metadata_source_passage_id",
        table_name="passage_extraction_metadata",
    )
    op.drop_index(
        "ix_passage_extraction_metadata_run_id",
        table_name="passage_extraction_metadata",
    )
    op.drop_index(
        "ix_passage_extraction_metadata_document_id",
        table_name="passage_extraction_metadata",
    )
    op.drop_table("passage_extraction_metadata")

    op.drop_index(
        "ix_extracted_temporal_user_document",
        table_name="extracted_temporal_mentions",
    )
    op.drop_index(
        "ix_extracted_temporal_mentions_user_id",
        table_name="extracted_temporal_mentions",
    )
    op.drop_index(
        "ix_extracted_temporal_mentions_source_passage_id",
        table_name="extracted_temporal_mentions",
    )
    op.drop_index(
        "ix_extracted_temporal_mentions_run_id",
        table_name="extracted_temporal_mentions",
    )
    op.drop_index(
        "ix_extracted_temporal_mentions_document_id",
        table_name="extracted_temporal_mentions",
    )
    op.drop_table("extracted_temporal_mentions")

    op.drop_index(
        "ix_extracted_relationships_user_id",
        table_name="extracted_relationships",
    )
    op.drop_index(
        "ix_extracted_relationships_user_document",
        table_name="extracted_relationships",
    )
    op.drop_index(
        "ix_extracted_relationships_source_passage_id",
        table_name="extracted_relationships",
    )
    op.drop_index(
        "ix_extracted_relationships_run_id",
        table_name="extracted_relationships",
    )
    op.drop_index(
        "ix_extracted_relationships_document_id",
        table_name="extracted_relationships",
    )
    op.drop_table("extracted_relationships")

    op.drop_index("ix_extracted_facts_user_id", table_name="extracted_facts")
    op.drop_index("ix_extracted_facts_user_document", table_name="extracted_facts")
    op.drop_index(
        "ix_extracted_facts_source_passage_id",
        table_name="extracted_facts",
    )
    op.drop_index("ix_extracted_facts_run_id", table_name="extracted_facts")
    op.drop_index("ix_extracted_facts_document_id", table_name="extracted_facts")
    op.drop_table("extracted_facts")

    op.drop_index("ix_extracted_entities_user_type", table_name="extracted_entities")
    op.drop_index("ix_extracted_entities_user_id", table_name="extracted_entities")
    op.drop_index(
        "ix_extracted_entities_source_passage_id",
        table_name="extracted_entities",
    )
    op.drop_index("ix_extracted_entities_run_id", table_name="extracted_entities")
    op.drop_index("ix_extracted_entities_document_id", table_name="extracted_entities")
    op.drop_table("extracted_entities")

    op.drop_index(
        "ix_semantic_runs_user_document_created",
        table_name="semantic_extraction_runs",
    )
    op.drop_index(
        "ix_semantic_extraction_runs_user_id",
        table_name="semantic_extraction_runs",
    )
    op.drop_index(
        "ix_semantic_extraction_runs_document_id",
        table_name="semantic_extraction_runs",
    )
    op.drop_table("semantic_extraction_runs")

    op.drop_index("uq_users_access_token_hash", table_name="users")
    op.drop_column("users", "access_token_hash")
