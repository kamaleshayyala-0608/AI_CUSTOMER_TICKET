"""Document product metadata, processing status, and ticket product fields.

Revision ID: 0005_document_product_metadata
Revises: 0004_ai_escalation_reason
Create Date: 2026-12-10 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0005_document_product_metadata"
down_revision = "0004_ai_escalation_reason"
branch_labels = None
depends_on = None


def upgrade():
    # ---- knowledge_documents: product & processing metadata ----
    op.add_column(
        "knowledge_documents",
        sa.Column("product_name", sa.String(length=200), nullable=True),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("product_id", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("description", sa.Text(), nullable=True),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("processing_status", sa.String(length=50), nullable=False, server_default="UPLOADED"),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("processing_error", sa.Text(), nullable=True),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("original_filename", sa.String(length=500), nullable=True),
    )
    op.add_column(
        "knowledge_documents",
        sa.Column("internal", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.create_index(
        op.f("ix_knowledge_documents_product_name"),
        "knowledge_documents", ["product_name"],
    )
    op.create_index(
        op.f("ix_knowledge_documents_product_id"),
        "knowledge_documents", ["product_id"],
    )
    op.create_index(
        op.f("ix_knowledge_documents_processing_status"),
        "knowledge_documents", ["processing_status"],
    )

    # ---- tickets: product context captured from AI conversations ----
    op.add_column(
        "tickets",
        sa.Column("product_name", sa.String(length=200), nullable=True),
    )
    op.add_column(
        "tickets",
        sa.Column("product_id", sa.String(length=100), nullable=True),
    )
    op.create_index(
        op.f("ix_tickets_product_id"),
        "tickets", ["product_id"],
    )


def downgrade():
    op.drop_index(op.f("ix_tickets_product_id"), table_name="tickets")
    op.drop_column("tickets", "product_id")
    op.drop_column("tickets", "product_name")
    op.drop_index(op.f("ix_knowledge_documents_processing_status"), table_name="knowledge_documents")
    op.drop_index(op.f("ix_knowledge_documents_product_id"), table_name="knowledge_documents")
    op.drop_index(op.f("ix_knowledge_documents_product_name"), table_name="knowledge_documents")
    op.drop_column("knowledge_documents", "internal")
    op.drop_column("knowledge_documents", "original_filename")
    op.drop_column("knowledge_documents", "processing_error")
    op.drop_column("knowledge_documents", "processing_status")
    op.drop_column("knowledge_documents", "description")
    op.drop_column("knowledge_documents", "product_id")
    op.drop_column("knowledge_documents", "product_name")
