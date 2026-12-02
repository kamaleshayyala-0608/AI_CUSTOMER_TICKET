# Testing

## Backend

Run from project root:

```bash
pytest tests/backend -q
```

Tests cover:
- Password hashing / verification
- RAG cosine similarity and chunking
- Ticket number generation (CS-100001 sequence)
- SLA status calculation (ON_TRACK / AT_RISK / BREACHED / COMPLETED)
- Embedding service fallback

## Frontend

```bash
cd frontend
npm run test
```

## Test Categories (per requirements)

- Authentication & authorization
- Ticket creation / assignment / status transitions
- SLA calculations
- Knowledge retrieval (approved only)
- AI service (Groq fallback)
- Human handoff
- API validation

## Integration (manual)

- React → FastAPI (API calls)
- FastAPI → PostgreSQL (SQLAlchemy)
- FastAPI → Groq (AI chat)
- FastAPI → n8n (webhooks)
- Reporting → Power BI (reports APIs)
