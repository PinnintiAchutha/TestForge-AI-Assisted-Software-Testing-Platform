# TestForge – AI-Assisted Software Testing Platform

**TestForge** is an enterprise-grade, locally executable AI-assisted software testing and quality management platform built with **FastAPI**, **SQLAlchemy**, **React**, **TypeScript**, **Recharts**, **scikit-learn**, **Pytest**, **coverage.py**, and **HTTPX**.

All AI capabilities run 100% locally using TF-IDF, cosine similarity, NLP keyword extraction, statistical failure clustering, and multi-factor risk prioritization—with zero external AI APIs or API keys required.

## Core Capabilities

1. **Authentication & RBAC**: JWT access/refresh tokens, bcrypt password hashing, password reset workflow, login activity tracking, and 4 enterprise roles (`admin`, `qa_engineer`, `developer`, `project_manager`).
2. **Project Management**: Multi-project workspaces, team member assignments, project configurations, testing history, and activity timelines.
3. **Test Case & Suite Management**: Manual & automated test cases, step-by-step editor, automatic version history, CSV/JSON import & export, and test suites.
4. **Local AI Test Case Generator**: Requirement NLP analysis, TF-IDF keyword extraction, requirement classification, Positive/Negative/Boundary-Value/Equivalence/Edge-Case generation, duplicate detection, quality scoring, and coverage advice.
5. **Automated Testing Engine**: AST safety validation prior to execution, isolated temporary execution directories, Pytest/Selenium/Playwright/HTTPX support, parallel workers, configurable timeouts, scheduled jobs, and live execution logs.
6. **AI Bug Detection & Bug Tracking**: Defect lifecycle management, comments, secure attachment uploads, automatic failure pattern clustering, duplicate bug detection, root-cause suggestions, debugging steps, and flaky test radar.
7. **API Testing Studio**: Collections, HTTPX request runner, status code assertions, response-time SLAs, JSON Schema validation, and execution history.
8. **Test Coverage & Prioritization**: Real `coverage.py` line & branch analysis, uncovered module detection, trend charts, and multi-factor AI test prioritization.
9. **Executive Dashboard & Reports**: Real-time Recharts analytics and downloadable PDF, Excel (`.xlsx`), CSV, and JSON reports.
10. **Notifications & Administration**: In-app notification center with preferences, audit logs, system configuration, database health, and background task monitoring.

## Quick Start (Local Development)

### 1. Backend
```powershell
cd backend
python -m app.seed
uvicorn app.main:app --reload --port 8000
```
Open Swagger API docs at `http://127.0.0.1:8000/docs`.

### 2. Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` and use the 1-click demo role buttons on the sign-in screen (or `admin@testforge.local` / `Admin@1234`).

## Documentation Index
- [Installation Guide](docs/INSTALLATION.md)
- [Architecture Overview](docs/ARCHITECTURE.md)
- [User Guide](docs/USER_GUIDE.md)
- [API Reference](docs/API_REFERENCE.md)
- [Deployment Guide](docs/DEPLOYMENT.md)
- [Changelog](CHANGELOG.md)
