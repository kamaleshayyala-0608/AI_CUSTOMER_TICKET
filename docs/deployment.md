# Deployment

## Docker (Recommended)

```bash
cp .env.example .env
# Set GROQ_API_KEY and other secrets in .env
docker-compose up -d
docker-compose exec backend alembic upgrade head
docker-compose exec backend python -m scripts.seed
```

Services:
- `postgres` — PostgreSQL + pgvector (port 5432)
- `backend` — FastAPI (port 8000)
- `frontend` — React dev server (port 5173)
- `n8n` — Workflow automation (port 5678)

## Production Checklist

- [ ] Replace all default secrets in `.env` (JWT_SECRET, GROQ_API_KEY, DB password)
- [ ] Use HTTPS (TLS termination at load balancer/ingress)
- [ ] Set `APP_ENV=production`
- [ ] Configure CORS `FRONTEND_URL` to production domain
- [ ] Run migrations: `alembic upgrade head`
- [ ] Seed only non-production data; never use real production credentials as seeds
- [ ] Configure n8n with authentication and HTTPS webhook URLs
- [ ] Set up log aggregation and monitoring
- [ ] Restrict file upload directory permissions
- [ ] Rotate JWT_SECRET periodically

## Environment Variables

See `.env.example` for the full list. Secrets must never be committed to Git.
