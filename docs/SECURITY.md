# Security & Governance Architecture

## 1. Authentication & Session Controls
- Passwords hashed with `bcrypt` (cost factor 12) and complexity validated via `app/core/validators.py`.
- Stateless HS256 JWT access tokens (`120m` default) and refresh tokens (`7d` default), plus revocable tracked `UserSession` records.
- Failed and successful login attempts recorded in `login_activities`.

## 2. Role-Based Access Control (RBAC) & Project ACLs
- Core roles: `admin`, `qa_engineer`, `developer`, `project_manager`, plus custom role creation and live permission editing in `/api/v1/governance`.
- Per-project `ProjectRoleOverride` grants/revocations evaluated via `resolve_user_project_permissions`.

## 3. Execution & Upload Hardening
- AST static inspection blocks `subprocess`, `shutil`, `ctypes`, `eval`, `exec`, and destructive OS calls prior to isolated execution.
- Bug attachment uploads enforce extension whitelists, max file sizes, and canonicalized paths.
- HTTP security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) and sliding-window rate limiting protect API endpoints.
