# Architecture Documentation

## System Overview

TestForge follows a modular layered architecture separating HTTP routing, schemas, business services, local AI engines, persistence models, and the React SPA.

```
frontend/ (React + TypeScript + Vite + Recharts)
   │  REST JSON / JWT Bearer (/api/v1/*)
   ▼
backend/app/
   ├── core/          # Settings, SQLAlchemy engine, JWT/bcrypt security, RateLimitMiddleware
   ├── models/        # 25+ normalized ORM models (Users, Projects, TestCases, Runs, Bugs, Coverage, API, Audit)
   ├── schemas/       # Pydantic v2 request/response validation schemas
   ├── ai/            # Local ML/NLP engines (TF-IDF, cosine similarity, failure clustering, prioritization)
   ├── services/      # Business logic (execution isolation, coverage.py, HTTPX API runner, PDF/XLSX/CSV reports)
   ├── api/v1/        # Versioned FastAPI REST routers
   └── main.py        # FastAPI application lifecycle & middleware stack
```

## Security & Isolation Controls
- **Authentication**: Stateless JWT access & refresh tokens signed with HS256 and `bcrypt` password hashing (cost 12).
- **RBAC**: Fine-grained permission matrix mapped to `admin`, `qa_engineer`, `developer`, and `project_manager` roles.
- **Script Isolation**: All uploaded/authored test scripts pass Python `ast` static inspection blocking `subprocess`, `shutil`, `ctypes`, `eval`, `exec`, and destructive OS calls before running in ephemeral `tempfile.TemporaryDirectory` sandboxes with configurable timeouts.
- **Path Traversal & File Upload Safety**: Target paths are canonicalized against the workspace root; bug attachments validate extension whitelists and file size caps.
- **Rate Limiting & Audit Logs**: In-memory sliding window rate limiter middleware + immutable `audit_logs` records for security-sensitive mutations.
