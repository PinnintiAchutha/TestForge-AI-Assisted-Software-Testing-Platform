# API Reference

Interactive OpenAPI / Swagger UI is served automatically at:
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

## Key Endpoint Groups (`/api/v1`)
- `/auth`: `POST /register`, `POST /login`, `POST /refresh`, `GET/PATCH /me`, `POST /change-password`, `POST /password-reset/request`, `POST /password-reset/confirm`, `GET /login-activities`
- `/projects`: `GET/POST /projects`, `GET/PATCH/DELETE /projects/{id}`, `GET/POST/DELETE /projects/{id}/members`, `GET /projects/{id}/activities`, `GET /projects/{id}/history`
- `/requirements`, `/test-cases`, `/test-suites`: Full CRUD, `GET /test-cases/{id}/versions`, `GET /test-cases/export/{project_id}`, `POST /test-cases/import/{project_id}`
- `/ai`: `POST /ai/generate-tests`, `GET /ai/analyze-bugs/{project_id}`, `POST /ai/prioritize-tests`, `GET /ai/history`
- `/execution`: `GET/POST /execution/scripts`, `POST /execution/scripts/{id}/validate`, `GET/POST /execution/runs`, `GET/POST /execution/scheduled-jobs`, `POST /execution/scheduled-jobs/{id}/trigger`
- `/api-testing`: `GET/POST /api-testing/collections`, `GET/POST /api-testing/requests`, `POST /api-testing/requests/{id}/execute`, `POST /api-testing/collections/{id}/execute`
- `/bugs`: `GET/POST /bugs`, `POST /bugs/from-result/{result_id}`, `PATCH /bugs/{id}`, `POST /bugs/{id}/comments`, `POST /bugs/{id}/attachments`
- `/coverage`: `POST /coverage/analyze`, `GET /coverage/project/{project_id}`
- `/dashboard` & `/reports`: `GET /dashboard`, `GET /reports`, `POST /reports/generate`, `GET /reports/{id}/download`
- `/notifications` & `/admin`: Notifications, preferences, users, roles, system configs, audit logs, health, background tasks, and usage stats.
- `/browser`: `GET /capabilities`, `POST /generate-pom`, `POST /compile-flow`, `POST /execute-flow`
- `/data-driven`: `GET/POST /datasets`, `POST /datasets/generate-synthetic`, `POST /datasets/{id}/validate`, `POST /datasets/import/{project_id}`, `GET /datasets/{id}/export`, `POST /parameterized-runs/execute`
- `/ci`: `GET/POST /webhooks`, `POST /webhooks/ingest/{id}`, `GET /github-actions/{project_id}`, `GET/POST /pipelines/trigger`, `GET/POST /quarantine`, `POST /quarantine/sync/{project_id}`
- `/quality-gates`: `POST /evaluate/{project_id}`, `GET /bug-sla/{project_id}`, `POST /bugs/bulk-triage`, `GET /team-workload/{project_id}`
- `/governance`: `GET /permissions`, `GET/POST /roles`, `PATCH /roles/{id}/permissions`, `GET/POST /project-acl`, `GET /effective-permissions/{project_id}`, `GET/POST /sessions`, `GET /security-events`, `GET /audit-export`
