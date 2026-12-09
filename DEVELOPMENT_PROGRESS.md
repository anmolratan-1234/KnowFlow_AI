# Development progress
Legend: WRITTEN = code exists, only Python syntax checked. VERIFIED = executed and passing locally (nothing is VERIFIED yet).

## Phase 1: foundation. WRITTEN
Settings, health/capabilities endpoints, error envelope, Celery wiring, Docker Compose, Vite scaffold.

## Phase 2: auth + organizations. WRITTEN
- Auth: register/login/refresh/logout/me/password change; refresh token in HttpOnly cookie with rotation + blacklist; client-header CSRF defence; `auth` throttle scope (ADR 0001).
- Organizations: Organization + Membership (ADMIN/MANAGER/EMPLOYEE; ACTIVE/INVITED/DISABLED), invitations (existing users only), accept, role/status change, removal; last-admin protection with row locking.
- Tenancy: `common/tenancy.py` (`require_membership`, `IsActiveOrgMember` for header-selected org). Non-members get 404, wrong role 403.
- Audit: `apps/audit` AuditLog + `record()`; events for register, login, password change, org create, invite/accept/update/remove.
- Tests (37, unexecuted): auth flows, cookie flags, refresh rotation/replay, logout blacklisting, cross-tenant 404s, RBAC, last-admin guard, audit, header-forgery.

## Needs local verification (Phase 1 + 2)
1. `makemigrations` / `migrate` (no migration files exist yet; generate and commit them).
2. `pytest` (needs Postgres). Likely trouble spots: simplejwt blacklist interplay in refresh/logout tests, test-client cookie handling, DRF throttle cache in tests.
3. `/api/v1/docs/` schema generation (drf-spectacular warnings expected, not errors).
4. `npm install && npm run build` for the frontend scaffold.
5. `docker compose up` (healthchecks, env_file requires `.env`).

## Known gaps
No pgvector migration yet (Phase 3b), no teams/team ACL (extensible later), invitations cannot target unregistered emails, no ESLint config, no frontend beyond the connectivity page.

## Next: Phase 3a (see docs/ROADMAP.md)
