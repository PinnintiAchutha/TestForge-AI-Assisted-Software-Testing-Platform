# Changelog

## [1.2.0] - 2026-12-16
### Added
- **Data-Driven Test Matrix & Synthetic Data Generator**: `TestDataset` and `ParameterizedRun` models, Faker-based nominal/BVA/invalid data generator, CSV/JSON/Excel import-export, dataset validator, parameterized execution engine, and `DataDrivenPage.tsx`.
- **Webhooks, CI/CD Pipeline Automation & Flaky Quarantine**: `WebhookEndpoint`, `CIPipelineBuild`, and `FlakyQuarantine` models, HMAC-SHA256 webhook ingestion, GitHub Actions YAML template generator, retry-aware pipeline triggers, and `CIPipelinePage.tsx`.
- **Advanced RBAC & Security Governance**: `ProjectRoleOverride`, `UserSession`, and `SecurityEvent` models, custom role builder, live permission matrix, project-level ACL overrides, session revocation, PDF/CSV security audit export, and `GovernancePage.tsx`.
- **Frontend Testing Expansion**: Expanded Vitest + React Testing Library test suites across authentication, dashboard KPIs/filters, shared components, and interactive pages.

## [1.1.0] - 2026-12-16
### Added
- **Selenium & Playwright Automation Studio**: POM generator, AST-validated flow compiler, DOM verifier with Pillow failure diagnostics, capabilities check, and `BrowserAutomationPage.tsx`.
- **Local ML Failure Prediction & Suite Optimizer**: `scikit-learn` RandomForest/LogisticRegression ensemble failure probability predictor, defect hotspot risk analyzer, and time-budgeted CI regression suite optimizer.
- **Advanced API Testing**: Recursive `{{variable}}` substitution, JSON dot-path multi-assertion evaluator, contract drift detector, and concurrent `p50/p95/p99` micro-benchmark runner.
- **Release Quality Gates & Bug SLA Governance**: Configurable project release gates (`PASSED`/`WARN`/`FAILED`), severity SLA & MTTR analytics, bulk bug triage, team workload summary, and `QualityGatesPage.tsx`.

## [1.0.0] - 2026-12-16
### Added
- Complete FastAPI backend with 11 modular API routers and 96 registered routes.
- Normalized SQLAlchemy 2.0 schema with 25+ tables and Alembic migration setup supporting SQLite and PostgreSQL.
- Local TF-IDF & NLP AI engines for test generation, duplicate detection, bug clustering, flaky test detection, and test prioritization.
- AST-validated isolated Automated Testing Engine with Pytest, Selenium, Playwright, and HTTPX support.
- Real `coverage.py` line and branch coverage analyzer.
- Downloadable PDF (`reportlab`), Excel (`openpyxl`), CSV, and JSON reporting engine.
- React 18 + TypeScript + Tailwind CSS + Recharts enterprise SaaS UI with dark/light theme.
- Sample runnable projects (`calculator_service`, `ecommerce_api`), Docker Compose stack, and automated tests.
