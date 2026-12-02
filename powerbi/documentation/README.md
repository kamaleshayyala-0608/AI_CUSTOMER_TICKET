# Power BI Integration

## Reporting-Ready APIs

FastAPI provides clean aggregated endpoints under `/api/reports`:

- `GET /reports/dashboard` — Ticket, agent, SLA, and AI metrics
- `GET /reports/powerbi/embed-token` — Power BI embed token (Administrator/Manager). Returns `501` when `POWERBI_*` settings are not configured.

## Database Views (reporting schema)

An Alembic migration (`0003_powerbi_reporting`) creates a `reporting` schema with read-only views for Power BI DirectQuery/import, plus a `powerbi_reader` role granted `SELECT` on the views:

1. **reporting.vw_ticket_metrics** — per-ticket metrics: category, priority, status, assigned agent, response/resolution minutes, SLA state
2. **reporting.vw_agent_performance** — per-agent assigned/resolved counts and average response/resolution minutes
3. **reporting.vw_sla_compliance** — per-ticket SLA status, deadlines, breach flag
4. **reporting.vw_ai_metrics** — aggregate AI metrics: conversations, messages, escalations, confirmed resolutions, negative feedback

Connect Power BI to these views using the `powerbi_reader` role.

## Suggested Data Model

Connect Power BI to these logical views:

1. **Ticket Metrics** — total, open, pending, resolved, escalated, closed by period
2. **Agent Metrics** — assigned, resolved, response time, resolution time per agent
3. **SLA Metrics** — on_track, at_risk, breached, completed counts
4. **AI Metrics** — conversations, escalations, confirmed resolutions, feedback
5. **Ticket Details** — ticket_number, category, priority, status, SLA state, timestamps

## Dashboards

- Executive Overview
- Agent Performance
- Ticket Analytics
- SLA Analytics
- AI Analytics

## Configuration

Power BI embedding and refresh strategy depend on the organization's Microsoft licensing and tenant configuration:

```
POWERBI_TENANT_ID=
POWERBI_CLIENT_ID=
POWERBI_CLIENT_SECRET=
POWERBI_EMBED_URL=
POWERBI_DATASET_ID=
POWERBI_REPORT_ID=
```

Set these in `.env` and configure the Power BI service principal with appropriate workspace access. When unset, `GET /reports/powerbi/embed-token` returns a clear `501`.

## Refresh Strategy

Schedule incremental refresh on ticket fact tables; use the `/api/reports/dashboard` endpoint for aggregated KPI cards.
