# API Documentation

Base URL: `http://localhost:8000/api`

Interactive docs: `http://localhost:8000/docs` (Swagger UI)

## Authentication
- `POST /auth/login` — OAuth2 password login, returns JWT access token
- `POST /auth/register` — Register a new user
- `GET /auth/me` — Current authenticated user

All protected endpoints require `Authorization: Bearer <token>`.

## Customers
- `POST /customers/` — Create customer profile
- `GET /customers/me` — Own profile
- `GET /customers/{id}` — Customer profile (Agent/Manager/Admin; Customer only own)
- `PATCH /customers/me` — Update own profile

## Tickets
- `POST /tickets/` — Create ticket
- `GET /tickets/` — List tickets with filters (status, priority, category, agent, sla_state, search, pagination)
- `GET /tickets/{id}` — Ticket detail
- `PATCH /tickets/{id}` — Update ticket
- `POST /tickets/{id}/assign` — Assign agent
- `POST /tickets/{id}/status` — Change status
- `POST /tickets/{id}/comments` — Add comment
- `GET /tickets/{id}/comments` — List comments
- `POST /tickets/{id}/attachments` — Upload attachment

## AI
- `POST /ai/chat` — Send message, get RAG-grounded answer
- `GET /ai/conversations` — List conversations
- `GET /ai/conversations/{id}/messages` — Messages
- `POST /ai/feedback` — Submit AI feedback
- `POST /ai/ticket-draft` — Build ticket draft from AI conversation
- `POST /ai/ticket-draft/submit` — Create ticket from AI conversation

## Knowledge
- `GET /knowledge/documents` — List documents (Customer sees APPROVED only)
- `POST /knowledge/documents` — Create document (Admin/Manager)
- `PATCH /knowledge/documents/{id}` — Update document
- `POST /knowledge/documents/{id}/approve` — Approve (Admin)
- `POST /knowledge/documents/{id}/reject` — Reject (Admin)
- `POST /knowledge/search` — Semantic search

## SLA
- `GET /sla/rules` — List SLA rules
- `POST /sla/rules` — Create rule (Admin)
- `PATCH /sla/rules/{id}` — Update rule (Admin)
- `POST /sla/evaluate` — Evaluate SLA statuses
- `GET /sla/at-risk` — At-risk tickets
- `GET /sla/breached` — Breached tickets

## Notifications
- `GET /notifications/` — List notifications
- `POST /notifications/mark-read` — Mark read

## Reports
- `GET /reports/dashboard` — Aggregated metrics (Admin/Manager)

## Admin
- `GET /users/` — List users
- `GET /users/roles/` — List roles
- `POST /users/roles/` — Create role
- `GET /admin/audit-logs` — Audit logs
- `POST /admin/audit-logs` — Create audit log

## Response Format

Success: `{ ...data }`
Error: `{ "detail": "error message" }` with appropriate HTTP status code.
