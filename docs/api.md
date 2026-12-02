# API Documentation

Base URL: `http://localhost:8000/api`

Interactive docs: `http://localhost:8000/docs` (Swagger UI)

## Authentication
- `POST /auth/login` — OAuth2 password login, returns JWT access token
- `POST /auth/register` — Register a new user (self-registration always creates a **Customer** role; client-supplied role is ignored. Staff accounts are created by Administrators via `/users`.)
- `GET /auth/me` — Current authenticated user

Startup guard: when `APP_ENV != development`, the backend refuses to start if `JWT_SECRET` is still the default placeholder `CHANGE_ME_IN_PRODUCTION`.

All protected endpoints require `Authorization: Bearer <token>`.

## Customers
- `POST /customers/` — Create customer profile
- `GET /customers/me` — Own profile
- `GET /customers/{id}` — Customer profile (Agent/Manager/Admin; Customer only own)
- `PATCH /customers/me` — Update own profile

## Tickets
- `GET /tickets/meta/lookups` — Categories, priorities, statuses (id + name); registered before `/{id}`
- `POST /tickets/` — Create ticket (Customer); defaults to `NEW` status when none supplied
- `GET /tickets/` — List tickets with filters (status, priority, category, agent, sla_state, search, pagination)
- `GET /tickets/{id}` — Ticket detail
- `PATCH /tickets/{id}` — Update ticket (Agent/Manager/Admin; Agents only on assigned or unassigned tickets)
- `POST /tickets/{id}/assign` — Assign agent (Administrator/Manager only)
- `POST /tickets/{id}/status` — Change status (Agent/Manager/Admin; Agents only on assigned or unassigned tickets). Sets `resolved_at` on RESOLVED, clears it on REOPENED.
- `POST /tickets/{id}/comments` — Add comment (first non-internal agent comment sets `first_response_at`)
- `GET /tickets/{id}/comments` — List comments
- `POST /tickets/{id}/attachments` — Upload attachment (invalid type -> 400; over `MAX_UPLOAD_SIZE_MB` -> 413; `file_size` stored)

## AI
- `POST /ai/chat` — Send message, get RAG-grounded answer
- `GET /ai/conversations` — List conversations
- `GET /ai/conversations/{id}/messages` — Messages
- `POST /ai/feedback` — Submit AI feedback
- `POST /ai/ticket-draft` — Build ticket draft from AI conversation
- `POST /ai/ticket-draft/submit` — Create ticket from AI conversation; `suggested_category`/`suggested_priority` are resolved to category/priority IDs so SLA deadlines are created.

## Knowledge
- `GET /knowledge/documents` — List documents (Customer sees APPROVED only)
- `POST /knowledge/documents` — Create document (Admin/Manager)
- `PATCH /knowledge/documents/{id}` — Update document (Admin/Manager). Only **Administrator** may set `status` to `APPROVED` (Managers are blocked with 403).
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
