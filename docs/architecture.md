# Architecture

## Overview

The AI-Powered Customer Support Management System is a three-tier web application:

1. **Frontend (React + TypeScript)** — Role-based UI for Customer, Agent, Manager, Administrator.
2. **Backend (FastAPI + Python)** — Core business logic, authentication, authorization, SLA, RAG/AI, API.
3. **Database (PostgreSQL + pgvector)** — Relational data + vector embeddings for knowledge retrieval.

## AI / RAG Flow

Customer Question → FastAPI → Question Processing → Knowledge Search → PostgreSQL + pgvector → Relevant Approved Documents → Groq LLM → Grounded Answer → Customer.

Only `APPROVED` knowledge documents are retrieved for customer-facing answers. The Groq API key is never exposed to the frontend.

## Service / Repository Structure

- `app/api/` — REST API route handlers
- `app/core/` — config, database engine, security (JWT, password hashing, RBAC)
- `app/models/` — SQLAlchemy ORM models
- `app/repositories/` — Data access layer (CRUD queries)
- `app/services/` — Business logic (AIService, RAGService, TicketService, SLAService, NotificationService, EmbeddingService)

## Security

- Secrets in environment variables only (`.env`, never committed)
- Backend enforces authorization; frontend role claims are never trusted
- Passwords hashed with bcrypt; JWT access tokens
- File uploads validated (extension, MIME, size, safe filename)
- Audit logs record actions without secrets

## n8n Integration

FastAPI exposes authenticated webhook endpoints. n8n handles downstream automation (notifications, reminders, escalations, reports). Core business logic remains in FastAPI.

## Power BI

Reporting-ready APIs under `/api/reports` provide clean aggregated metrics for ticket, agent, SLA, and AI analytics.
