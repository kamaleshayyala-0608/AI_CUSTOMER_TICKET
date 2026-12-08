"""Add escalation_reason to AI conversations.

Revision ID: 0004_ai_escalation_reason
Revises: 0003_powerbi_reporting
Create Date: 2026-12-08 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0004_ai_escalation_reason"
down_revision = "0003_powerbi_reporting"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "ai_conversations",
        sa.Column("escalation_reason", sa.String(length=100), nullable=True),
    )


def downgrade():
    op.drop_column("ai_conversations", "escalation_reason")
