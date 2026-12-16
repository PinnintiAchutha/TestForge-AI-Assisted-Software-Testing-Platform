# Installation Guide

## Prerequisites
- Python 3.12+
- Node.js 20+ and npm 10+
- Git (optional for version control)
- Docker & Docker Compose (optional for containerized PostgreSQL/Redis deployment)

## Local Setup

### 1. Environment Configuration
Copy `.env.example` to `.env` in the repository root and customize `SECRET_KEY` or `DATABASE_URL` if using PostgreSQL. By default, TestForge uses local SQLite (`backend/testforge.db`) with zero external setup.

### 2. Backend Dependencies & Database Seed
```powershell
cd backend
pip install -r requirements.txt
python -m app.seed
```

### 3. Run Backend API Server
```powershell
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 4. Frontend Dependencies & Dev Server
```powershell
cd frontend
npm install
npm run dev
```

## Seeded Demo Accounts
| Role | Email | Password |
|---|---|---|
| Admin | `admin@testforge.io` | `Admin@1234` |
| QA Engineer | `qa@testforge.io` | `QaLead@1234` |
| Developer | `dev@testforge.io` | `DevAlex@1234` |
| Project Manager | `pm@testforge.io` | `PmPriya@1234` |
