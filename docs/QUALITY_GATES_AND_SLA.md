# Release Quality Gates & Bug SLA Governance

## 1. Release Quality Gate Thresholds
Projects evaluate five release readiness criteria via `POST /api/v1/quality-gates/evaluate/{project_id}`:
- `min_pass_rate`: Default `85.0%`
- `min_line_coverage`: Default `75.0%`
- `max_open_blockers`: Default `0`
- `max_open_critical`: Default `2`
- `min_automation_pct`: Default `40.0%`

## 2. Defect Severity SLAs & MTTR
- **Blocker**: 4 hours
- **Critical**: 24 hours
- **Major**: 72 hours
- **Minor**: 168 hours
- **Trivial**: 336 hours

Use `GET /api/v1/quality-gates/bug-sla/{project_id}` to track breached/at-risk defects, aging buckets, and MTTR, and `POST /api/v1/quality-gates/bugs/bulk-triage` for bulk defect triage.
