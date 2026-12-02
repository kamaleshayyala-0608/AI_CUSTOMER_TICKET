# Database Design

The schema uses PostgreSQL with pgvector. Primary keys are UUIDs. Timestamps and audit fields are included on all tables. Soft-delete/archive via status fields.

## Core Tables

- `roles` — Role definitions (Administrator, Manager, Agent, Customer)
- `users` — Auth users (email, password_hash, role, active, verified)
- `customers` — Customer profiles linked to users
- `agents` — Support agents linked to users
- `ticket_categories` — Configurable ticket categories
- `ticket_priorities` — Configurable priorities (LOW, MEDIUM, HIGH, CRITICAL)
- `ticket_statuses` — Configurable statuses (NEW, ASSIGNED, IN_PROGRESS, PENDING, RESOLVED, CLOSED, REOPENED, ESCALATED)
- `tickets` — Core ticket entity with ticket_number (CS-100001...), SLA fields, AI summary
- `ticket_comments` — Comments (internal / customer-visible)
- `ticket_attachments` — File attachments
- `ticket_assignments` — Assignment history
- `ticket_status_history` — Status transition history
- `sla_rules` — Configurable SLA targets per priority
- `sla_records` — Per-ticket SLA tracking (status: ON_TRACK/AT_RISK/BREACHED/COMPLETED)
- `knowledge_documents` — KB articles (DRAFT, PENDING_APPROVAL, APPROVED, REJECTED, ARCHIVED)
- `knowledge_chunks` — Chunked content with pgvector embeddings (Vector(384))
- `ai_conversations` — AI chat sessions
- `ai_messages` — Chat messages with sources
- `ai_feedback` — Customer feedback on AI answers
- `notifications` — In-app notifications
- `audit_logs` — Audit trail (action, entity_type, entity_id, metadata, timestamp)

## Indexes

Indexes on foreign keys, `tickets.ticket_number`, `tickets.sla_status`, `sla_records.sla_status`, `audit_logs.timestamp`, `knowledge_chunks.document_id`.

## Migrations

Alembic is used for schema migrations.

```bash
cd backend
alembic revision --autogenerate -m "description"
alembic upgrade head
```

Initial migration: `migrations/versions/0001_initial.py`.
