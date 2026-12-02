# AI-Powered Customer Support Management System

A full-stack Customer Support Management System with AI-powered first-level support, RAG-based knowledge retrieval, SLA management, role-based access control, n8n automation, and Power BI-ready reporting.

## Architecture

```
frontend/   React + TypeScript + Vite + Tailwind CSS
backend/    FastAPI + SQLAlchemy + Alembic + pgvector + Groq
db/         PostgreSQL + pgvector (Docker)
n8n         Workflow automation
```

## Tech Stack

- **Frontend:** React 18, TypeScript, React Router, Axios, Tailwind CSS, Lucide React, Sonner, Vite
- **Backend:** Python 3.13, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic, python-jose, passlib, httpx, pgvector, sentence-transformers
- **Database:** PostgreSQL + pgvector
- **AI:** Groq (llama-3.1-8b-instant), RAG with pgvector semantic search
- **Automation:** n8n webhooks
- **Reporting:** Power BI-ready reporting APIs

## Project Structure

```
customer-support-system/
├── backend/              FastAPI application
│   ├── app/
│   │   ├── api/          REST API routers
│   │   ├── core/         config, database, security
│   │   ├── models/       SQLAlchemy models
│   │   ├── repositories/ Data access layer
│   │   └── services/     Business logic (auth, AI, RAG, ticket, SLA, notification)
│   ├── migrations/       Alembic migrations
│   ├── scripts/          Seed data
│   ├── requirements.txt
│   ├── Dockerfile
│   └── alembic.ini
├── frontend/             React application
│   ├── src/
│   │   ├── components/   UI components
│   │   ├── pages/        Role-based pages
│   │   ├── contexts/     Auth context
│   │   ├── services/     API services
│   │   ├── types/        TypeScript types
│   │   └── layouts/      Layouts
│   ├── package.json
│   ├── vite.config.ts
│   └── Dockerfile
├── n8n/workflows/        n8n workflow definitions
├── powerbi/documentation/ Power BI integration notes
├── docs/                 Architecture, API, database, deployment, testing docs
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## Environment Configuration

Copy `.env.example` to `.env` and fill in the values provided by the project owner:

```
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
GROQ_API_KEY=YOUR_GROQ_API_KEY
JWT_SECRET=CHANGE_ME_IN_PRODUCTION
FRONTEND_URL=http://localhost:5173
BACKEND_URL=http://localhost:8000
N8N_WEBHOOK_BASE_URL=
```

Never commit `.env` or secrets to Git.

## Quick Start (Docker)

```bash
# 1. Clone and configure
cp .env.example .env
# edit .env with your GROQ_API_KEY and DATABASE_URL

# 2. Start all services
docker-compose up -d

# 3. Seed the database
docker-compose exec backend python -m scripts.seed

# 4. Access
# Frontend: http://localhost:5173
# Backend API: http://localhost:8000 (docs at /docs)
# n8n: http://localhost:5678
```

## Quick Start (Local)

### Backend
```bash
cd backend
python -m pip install -r requirements.txt
cp ../.env.example .env
# edit .env
alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### n8n
```bash
docker run -it -p 5678:5678 n8nio/n8n
```

## Development Credentials (seed data)

| Role | Email | Password |
|------|-------|----------|
| Administrator | admin@example.com | Admin123! |
| Manager | manager@example.com | Manager123! |
| Agent | agent@example.com | Agent123! |
| Customer | customer@example.com | Customer123! |

## Key Features

- Customer registration/login, profile management
- AI chat with RAG (Groq + pgvector) using approved knowledge only
- Human handoff / ticket creation from AI chat
- Ticket management (status, priority, category, assignment, SLA)
- Agent, Manager, Administrator dashboards
- Knowledge base with approval workflow (DRAFT → PENDING_APPROVAL → APPROVED/REJECTED)
- SLA rules, tracking, at-risk/breached detection
- Notifications and audit logging
- n8n webhook integration for automation
- Power BI-ready reporting APIs
- File attachments with validation
- Role-based access control enforced on backend

## API Documentation

FastAPI auto-generated docs: `http://localhost:8000/docs`

## Testing

```bash
# Backend
cd backend
pip install -r requirements.txt
cd ..
pytest tests/backend -q

# Frontend
cd frontend
npm run test
```

## Security

- Groq API key and database credentials are backend-only
- JWT authentication with role-based authorization
- Password hashing (bcrypt)
- CORS, input validation, file upload validation
- Audit logging (no secrets stored)
- Backend enforces authorization (never trust frontend roles)

## License

Internal use.
