# Advanced API Testing Guide

## 1. Variable Substitution & Assertions
Use `POST /api/v1/api-testing/requests/{id}/execute-advanced` with `env_vars` (`{{base_url}}`, `{{random_uuid}}`, `{{timestamp}}`) and structured dot-path assertions (`body.status eq ok`, `body.items.length gte 1`, `latency_ms lte 500`).

## 2. OpenAPI Import & cURL Export
- `POST /api/v1/api-testing/collections/{id}/import-openapi`: Imports OpenAPI 3.x paths into requests.
- `GET /api/v1/api-testing/requests/{id}/curl`: Generates copyable cURL commands.

## 3. Contract Drift & Micro-Benchmarking
- `POST /api/v1/api-testing/contract-drift`: Detects missing fields, new fields, and type mismatches.
- `POST /api/v1/api-testing/requests/{id}/benchmark`: Measures concurrent throughput (RPS) and `p50`/`p95`/`p99` latency.
