# Contributing to TestForge

Thank you for contributing to **TestForge – AI-Assisted Software Testing Platform**!

## Branching & Pull Request Workflow
1. Create a descriptive feature or fix branch off `main` (for example: `feat/risk-matrix-service`, `fix/csv-formula-escaping`, `test/quality-gates-ui`).
2. Keep each PR focused on a single cohesive module, enhancement, bug fix, or test suite.
3. Include unit or component tests for every new backend service or frontend utility/page.
4. Ensure no external paid APIs or secrets are introduced—all AI features must remain locally executable.

## Focused Verification Commands
To keep feedback loops fast, run focused tests for the modules you modified before opening a PR:

### Backend (from `backend/`)
```bash
python -m pytest tests/test_<module>.py -v
```

### Frontend (from `frontend/`)
```bash
npx vitest run src/test/<module>.test.tsx
npm run build
```

## Code Quality Checklist
- [ ] Docstrings added to new public functions and modules
- [ ] No hardcoded credentials or unsafe subprocess execution
- [ ] CSV/Markdown/SVG exports properly escaped/sanitized
- [ ] Focused backend/frontend tests pass without skipped assertions
- [ ] Relevant documentation in `docs/` updated if configuration or routes changed
