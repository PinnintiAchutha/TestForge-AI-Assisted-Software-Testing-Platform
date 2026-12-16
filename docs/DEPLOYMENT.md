# Deployment Guide

## Docker Compose (Production-Style Stack)
TestForge includes `docker-compose.yml` orchestrating PostgreSQL 16, Redis 7, the FastAPI backend, and Nginx serving the built React SPA.

```powershell
docker compose up --build -d
```

Once running:
- Frontend UI: `http://localhost`
- Backend API & Swagger: `http://localhost:8000/docs`

To initialize enterprise sample data inside the container:
```powershell
docker compose exec backend python -m app.seed
```

## Database Migrations (Alembic)
For schema migrations against PostgreSQL or SQLite:
```powershell
cd backend
alembic revision --autogenerate -m "schema update"
alembic upgrade head
```

## Production Hardening Checklist
1. Set a strong random `SECRET_KEY` via environment variables.
2. Set `DEBUG=false` and restrict `CORS_ORIGINS` to your production domain.
3. Use PostgreSQL (`postgresql+psycopg2://...`) behind TLS and schedule regular backups.
4. Set `CELERY_ENABLED=true` with a dedicated Celery worker if scaling background executions across multiple hosts.
