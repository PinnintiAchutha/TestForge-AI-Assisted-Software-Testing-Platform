# Data-Driven Testing & Synthetic Data Guide

## 1. Synthetic Dataset Generation
Use `POST /api/v1/data-driven/datasets/generate-synthetic` or the **Data-Driven Matrix** page to generate:
- **Nominal rows**: Faker-seeded realistic inputs matching field types (`string`, `integer`, `float`, `email`, `boolean`, `uuid`, `date`, `password`, `url`, `enum`).
- **Boundary-Value rows**: Automatic `min`, `max`, `min-1`, `max+1`, and empty string boundaries.
- **Invalid & Edge-Case probes**: Nulls, SQL injection strings, XSS probes, Unicode emojis, and type mismatches.

## 2. Import / Export & Parameterized Execution
- Import and export datasets in **CSV**, **JSON**, and **Excel (`.xlsx`)**.
- Parameterized scripts read each row from `os.environ['TESTFORGE_ROW_JSON']` inside isolated pytest runs, generating per-row pass/fail diagnostics.
