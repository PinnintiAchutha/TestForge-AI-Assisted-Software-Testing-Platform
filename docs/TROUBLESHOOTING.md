# TestForge Troubleshooting Guide

This guide covers common issues encountered when running TestForge locally across Windows, macOS, and Linux environments.

## 1. Backend & Pytest Issues

### Slow or Hanging `TestClient` Tests on Windows Sandbox
- **Symptom**: `starlette.testclient.TestClient` hangs indefinitely when run inside a restricted network sandbox (`socket.socketpair()` blocked).
- **Resolution**: Run backend integration tests with direct local host sockets enabled, and use `-o timeout=30` when running larger subsets.

### SQLite `database is locked` During Concurrent Tasks
- **Symptom**: Parallel background jobs write simultaneously to local SQLite.
- **Resolution**: Enable WAL journal mode or switch `DATABASE_URL` in `.env` to PostgreSQL (`postgresql+psycopg2://...`) for multi-worker production workloads.

## 2. Automated Testing Engine

### Missing Playwright Browser Binaries
- **Symptom**: `Executable doesn't exist` when triggering Chromium automation jobs.
- **Resolution**: Install local Playwright browser binaries once via:
  ```bash
  playwright install chromium
  ```

### Execution Timeouts
- **Symptom**: Long-running Selenium/Pytest suites stop at 60 seconds.
- **Resolution**: Increase `EXECUTION_TIMEOUT_SECONDS` in `backend/app/core/config.py` or `.env` (recommended range `5` to `600` seconds).

## 3. Frontend & API Connectivity

### 401 Unauthorized Loops After Backend Restart
- **Resolution**: Clear stale JWT tokens in browser `localStorage` or log out and sign back in to obtain a fresh access/refresh token pair.

### CORS Origin Rejected
- **Resolution**: Verify `CORS_ORIGINS` includes your local Vite origin (`http://localhost:5173` or `http://127.0.0.1:5173`).
