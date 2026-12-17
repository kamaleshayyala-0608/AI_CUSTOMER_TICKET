"""Add email notification history table.

Revision ID: 0006_email_notification_history
Revises: 0005_document_product_metadata
Create Date: 2026-12-16 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0006_email_notification_history"
down_revision = "0005_document_product_metadata"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "email_notification_history",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ticket_id", postgresql.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("recipient_email", sa.String(length=255), nullable=False),
        sa.Column("recipient_user_id", postgresql.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column("notification_type", sa.String(length=100), nullable=False, index=True),
        sa.Column("email_subject", sa.String(length=500), nullable=False),
        sa.Column("trigger_event", sa.String(length=100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=True),
        sa.Column("delivery_status", sa.String(length=50), nullable=False, server_default=sa.text("'PENDING'")),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("reminder_interval", sa.String(length=50), nullable=True),
        sa.Column("idempotency_key", sa.String(length=200), nullable=True, unique=True, index=True),
        sa.ForeignKeyConstraint(["ticket_id"], ["tickets.id"], ),
        sa.ForeignKeyConstraint(["recipient_user_id"], ["users.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade():
    op.drop_table("email_notification_history")
