"""Power BI reporting schema, views, and read-only role.

Revision ID: 0003_powerbi_reporting
Revises: 0002_pgvector_sequence
Create Date: 2026-12-02 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0003_powerbi_reporting"
down_revision = "0002_pgvector_sequence"
branch_labels = None
depends_on = None

READER_ROLE = "powerbi_reader"
REPORTING_SCHEMA = "reporting"


def upgrade():
    # Reporting schema
    op.execute(f'CREATE SCHEMA IF NOT EXISTS "{REPORTING_SCHEMA}"')

    # ---- vw_ticket_metrics ----
    op.execute(f"""
    CREATE OR REPLACE VIEW "{REPORTING_SCHEMA}".vw_ticket_metrics AS
    SELECT
        t.id AS ticket_id,
        t.ticket_number,
        t.customer_id,
        tc.name AS category,
        tp.name AS priority,
        ts.name AS status,
        a.name AS assigned_agent_name,
        t.created_at,
        t.first_response_at,
        t.resolved_at,
        t.closed_at,
        CASE
            WHEN t.first_response_at IS NOT NULL AND t.created_at IS NOT NULL
            THEN EXTRACT(EPOCH FROM (t.first_response_at - t.created_at)) / 60.0
        END AS response_minutes,
        CASE
            WHEN t.resolved_at IS NOT NULL AND t.created_at IS NOT NULL
            THEN EXTRACT(EPOCH FROM (t.resolved_at - t.created_at)) / 60.0
        END AS resolution_minutes,
        t.sla_status,
        t.source
    FROM tickets t
    LEFT JOIN ticket_categories tc ON tc.id = t.category_id
    LEFT JOIN ticket_priorities tp ON tp.id = t.priority_id
    LEFT JOIN ticket_statuses ts ON ts.id = t.status_id
    LEFT JOIN agents a ON a.id = t.assigned_agent_id;
    """)

    # ---- vw_agent_performance ----
    op.execute(f"""
    CREATE OR REPLACE VIEW "{REPORTING_SCHEMA}".vw_agent_performance AS
    SELECT
        a.id AS agent_id,
        a.name AS agent_name,
        a.email,
        COUNT(t.id) FILTER (WHERE t.assigned_agent_id = a.id) AS assigned_tickets,
        COUNT(t.id) FILTER (WHERE t.assigned_agent_id = a.id AND ts.name = 'RESOLVED') AS resolved_tickets,
        ROUND(
            AVG(CASE
                WHEN t.first_response_at IS NOT NULL AND t.created_at IS NOT NULL
                THEN EXTRACT(EPOCH FROM (t.first_response_at - t.created_at)) / 60.0
            END)::numeric, 2
        ) AS avg_response_time_minutes,
        ROUND(
            AVG(CASE
                WHEN t.resolved_at IS NOT NULL AND t.created_at IS NOT NULL
                THEN EXTRACT(EPOCH FROM (t.resolved_at - t.created_at)) / 60.0
            END)::numeric, 2
        ) AS avg_resolution_time_minutes,
        COUNT(t.id) FILTER (WHERE t.assigned_agent_id = a.id AND ts.name NOT IN ('RESOLVED', 'CLOSED')) AS open_tickets
    FROM agents a
    LEFT JOIN tickets t ON t.assigned_agent_id = a.id
    LEFT JOIN ticket_statuses ts ON ts.id = t.status_id
    GROUP BY a.id, a.name, a.email;
    """)

    # ---- vw_sla_compliance ----
    op.execute(f"""
    CREATE OR REPLACE VIEW "{REPORTING_SCHEMA}".vw_sla_compliance AS
    SELECT
        sr.id AS sla_record_id,
        t.id AS ticket_id,
        t.ticket_number,
        sr.sla_status,
        sr.response_deadline,
        sr.resolution_deadline,
        sr.first_response_at,
        sr.resolved_at,
        sr.breach_at,
        (sr.sla_status = 'ON_TRACK') AS on_track,
        (sr.sla_status = 'AT_RISK') AS at_risk,
        (sr.sla_status = 'BREACHED') AS breached,
        (sr.sla_status = 'COMPLETED') AS completed
    FROM sla_records sr
    JOIN tickets t ON t.id = sr.ticket_id;
    """)

    # ---- vw_ai_metrics ----
    op.execute(f"""
    CREATE OR REPLACE VIEW "{REPORTING_SCHEMA}".vw_ai_metrics AS
    SELECT
        (SELECT COUNT(*) FROM ai_conversations) AS total_conversations,
        (SELECT COUNT(*) FROM ai_messages) AS total_messages,
        (SELECT COUNT(*) FROM ai_messages WHERE role = 'assistant') AS ai_responses,
        (SELECT COUNT(*) FROM ai_conversations WHERE escalated = true) AS human_escalations,
        (SELECT COUNT(*) FROM ai_feedback WHERE resolved = true) AS customer_confirmed_resolutions,
        (SELECT COUNT(*) FROM ai_feedback WHERE helpful = false) AS negative_feedback;
    """)

    # Read-only role for Power BI
    op.execute("""
    DO $$
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'powerbi_reader') THEN
            CREATE ROLE powerbi_reader NOLOGIN;
        END IF;
    END $$;
    """)
    op.execute('GRANT USAGE ON SCHEMA "reporting" TO powerbi_reader')
    op.execute('GRANT SELECT ON ALL TABLES IN SCHEMA "reporting" TO powerbi_reader')
    op.execute('ALTER DEFAULT PRIVILEGES IN SCHEMA "reporting" GRANT SELECT ON TABLES TO powerbi_reader')


def downgrade():
    op.execute(f'REVOKE ALL ON ALL TABLES IN SCHEMA "{REPORTING_SCHEMA}" FROM {READER_ROLE}')
    op.execute(f'REVOKE USAGE ON SCHEMA "{REPORTING_SCHEMA}" FROM {READER_ROLE}')
    op.execute(f'DROP ROLE IF EXISTS {READER_ROLE}')
    op.execute(f'DROP VIEW IF EXISTS "{REPORTING_SCHEMA}".vw_ai_metrics')
    op.execute(f'DROP VIEW IF EXISTS "{REPORTING_SCHEMA}".vw_sla_compliance')
    op.execute(f'DROP VIEW IF EXISTS "{REPORTING_SCHEMA}".vw_agent_performance')
    op.execute(f'DROP VIEW IF EXISTS "{REPORTING_SCHEMA}".vw_ticket_metrics')
    op.execute(f'DROP SCHEMA IF EXISTS "{REPORTING_SCHEMA}"')
