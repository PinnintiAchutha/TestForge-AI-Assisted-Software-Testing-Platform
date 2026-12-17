# CI/CD & GitHub Actions Integration Guide

## 1. Webhook Security (HMAC-SHA256)
Every TestForge webhook endpoint signs and verifies payloads using `X-Hub-Signature-256` / `X-TestForge-Signature` (`sha256=<hex_digest>`).

## 2. Generating a Workflow
Query `GET /api/v1/ci/github-actions/{project_id}` or open **CI/CD & Quarantine** in the TestForge UI to copy a ready-to-commit `.github/workflows/testforge-qa.yml`.

## 3. Retry Policy & Flaky Quarantine
- Tests flagged by `detect_flaky_tests` can be placed in `quarantined` status.
- Pipeline builds (`POST /api/v1/ci/pipelines/trigger`) support `retry_limit` (0–5) and ignore quarantined failures when computing build pass/fail status.
