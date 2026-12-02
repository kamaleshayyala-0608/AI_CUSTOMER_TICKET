# n8n Integration

## Overview

FastAPI owns core business logic (auth, tickets, SLA, authorization, data validation). n8n handles downstream automation via authenticated webhooks.

## Webhook Endpoints (FastAPI → n8n)

FastAPI calls n8n webhooks from the NotificationService:
- Ticket created → customer confirmation
- Ticket assigned → agent notification
- SLA at risk / breached → reminders and escalation
- Ticket resolved → customer notification + feedback request

n8n must be configured with authentication (Basic Auth or Bearer token). Never allow unauthenticated webhooks to modify ticket data.

## Workflows

1. `01-ticket-created.json` — Customer confirmation
2. `02-ticket-assigned.json` — Agent notification
3. `03-sla-reminder.json` — Scheduled SLA check → notify at-risk
4. `04-sla-breach.json` — SLA breach escalation
5. `05-ticket-resolution.json` — Resolution feedback request
6. `06-scheduled-summary.json` — Daily support summary

## Setup

1. Install n8n (Docker: `docker run -it -p 5678:5678 n8nio/n8n`)
2. Import each workflow JSON into n8n
3. Configure credentials (Basic Auth / API token)
4. Set `N8N_WEBHOOK_BASE_URL` in backend `.env`
5. Configure webhook URLs in FastAPI NotificationService

## Security

- All n8n webhooks require authentication
- FastAPI validates all data before sending to n8n
- n8n never writes directly to the database
