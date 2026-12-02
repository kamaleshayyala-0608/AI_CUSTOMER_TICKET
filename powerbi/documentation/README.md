# Power BI Integration

## Reporting-Ready APIs

FastAPI provides clean aggregated endpoints under `/api/reports`:

- `GET /reports/dashboard` — Ticket, agent, SLA, and AI metrics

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
```

Set these in `.env` and configure the Power BI service principal with appropriate workspace access.

## Refresh Strategy

Schedule incremental refresh on ticket fact tables; use the `/api/reports/dashboard` endpoint for aggregated KPI cards.
