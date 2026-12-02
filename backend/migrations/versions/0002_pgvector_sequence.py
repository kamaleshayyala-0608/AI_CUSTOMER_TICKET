"""Add pgvector embedding column and ticket number sequence.

Revision ID: 0002_pgvector_sequence
Revises: 0001_initial
Create Date: 2026-12-02 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

# revision identifiers, used by Alembic.
revision = "0002_pgvector_sequence"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    # Enable pgvector extension
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # Replace text embedding with a real vector column
    op.alter_column(
        "knowledge_chunks",
        "embedding",
        existing_type=sa.Text(),
        type_=Vector(384),
        postgresql_using="embedding::vector(384)",
        existing_nullable=True,
    )

    # Replace racy generate_ticket_number with a PostgreSQL sequence
    op.execute("CREATE SEQUENCE IF NOT EXISTS ticket_number_seq START 100001")
    op.create_index(
        op.f("ix_knowledge_chunks_embedding"),
        "knowledge_chunks",
        ["embedding"],
        postgresql_using="hnsw",
        postgresql_with={"m": 16, "ef_construction": 64},
        postgresql_opclasses={"embedding": "vector_cosine_ops"},
    )


def downgrade():
    op.drop_index(op.f("ix_knowledge_chunks_embedding"), table_name="knowledge_chunks")
    op.execute("DROP SEQUENCE IF EXISTS ticket_number_seq")
    op.alter_column(
        "knowledge_chunks",
        "embedding",
        existing_type=Vector(384),
        type_=sa.Text(),
        postgresql_using="embedding::text",
        existing_nullable=True,
    )
    op.execute("DROP EXTENSION IF EXISTS vector")
