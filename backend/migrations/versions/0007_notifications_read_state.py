"""Add ticket linkage, read state, and deduplication to notifications.

Revision ID: 0007_notifications_read_state
Revises: 0006_email_notification_history
Create Date: 2026-12-17 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0007_notifications_read_state"
down_revision = "0006_email_notification_history"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("notifications", sa.Column("ticket_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("notifications", sa.Column("read_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("notifications", sa.Column("dedup_key", sa.String(length=300), nullable=True))

    op.create_index(
        "ix_notifications_ticket_id", "notifications", ["ticket_id"], if_not_exists=True
    )
    op.create_index(
        "ix_notifications_user_id", "notifications", ["user_id"], if_not_exists=True
    )
    op.create_index(
        "ix_notifications_customer_id", "notifications", ["customer_id"], if_not_exists=True
    )
    op.create_index(
        "ix_notifications_user_id_is_read",
        "notifications",
        ["user_id", "is_read"],
        if_not_exists=True,
    )
    op.create_index(
        "ix_notifications_customer_id_is_read",
        "notifications",
        ["customer_id", "is_read"],
        if_not_exists=True,
    )
    op.create_index(
        "ix_notifications_dedup_key",
        "notifications",
        ["dedup_key"],
        unique=True,
        if_not_exists=True,
    )
    op.create_foreign_key(
        "fk_notifications_ticket_id",
        "notifications",
        "tickets",
        ["ticket_id"],
        ["id"],
    )


def downgrade():
    op.drop_constraint("fk_notifications_ticket_id", "notifications", type_="foreignkey")
    op.drop_index("ix_notifications_dedup_key", table_name="notifications", if_exists=True)
    op.drop_index(
        "ix_notifications_customer_id_is_read", table_name="notifications", if_exists=True
    )
    op.drop_index(
        "ix_notifications_user_id_is_read", table_name="notifications", if_exists=True
    )
    op.drop_index("ix_notifications_ticket_id", table_name="notifications", if_exists=True)
    op.drop_index("ix_notifications_customer_id", table_name="notifications", if_exists=True)
    op.drop_index("ix_notifications_user_id", table_name="notifications", if_exists=True)
    op.drop_column("notifications", "dedup_key")
    op.drop_column("notifications", "read_at")
    op.drop_column("notifications", "ticket_id")