"""track document-level embedding space for local model compatibility

Revision ID: 4c82a1d1b3e7
Revises: b273bc5f206a
Create Date: 2026-12-21

"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "4c82a1d1b3e7"
down_revision: str | Sequence[str] | None = "b273bc5f206a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column("embedding_model", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "documents",
        sa.Column("embedding_dimension", sa.Integer(), nullable=True),
    )

    op.execute(
        sa.text(
            """
            WITH model_groups AS (
                SELECT
                    document_id,
                    min(embedding_model) AS embedding_model,
                    min(embedding_dimension) AS embedding_dimension,
                    count(*) AS passage_count,
                    count(*) FILTER (
                        WHERE embedding IS NOT NULL
                          AND embedding_model IS NOT NULL
                          AND embedding_dimension IS NOT NULL
                    ) AS embedded_count,
                    count(DISTINCT embedding_model) AS model_count,
                    count(DISTINCT embedding_dimension) AS dimension_count
                FROM passages
                WHERE duplicate_of_id IS NULL
                GROUP BY document_id
            )
            UPDATE documents AS d
            SET embedding_model = grouped.embedding_model,
                embedding_dimension = grouped.embedding_dimension
            FROM model_groups AS grouped
            WHERE grouped.document_id = d.id
              AND grouped.passage_count > 0
              AND grouped.passage_count = grouped.embedded_count
              AND grouped.model_count = 1
              AND grouped.dimension_count = 1
            """
        )
    )


def downgrade() -> None:
    op.drop_column("documents", "embedding_dimension")
    op.drop_column("documents", "embedding_model")
