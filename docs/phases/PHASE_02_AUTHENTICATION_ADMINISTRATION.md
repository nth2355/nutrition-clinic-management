# Phase 2 — Authentication, RBAC & Administration

**Status:** IMPLEMENTED & VERIFIED

## Scope

Implemented server-side authentication, RBAC, account/staff/schedule/service administration
and audit infrastructure for QT01–QT05. Customer account lifecycle, QR access, clinical
care, billing and AI Agent remain out of scope.

## Verification

- Backend: 50 passed, 0 failed
- Frontend workflow: 9 passed, 0 failed
- Frontend typecheck: passed
- Production build: passed to `.test-build/phase2-final`
- Alembic head: `20261229_0002`
- Alembic check: no new upgrade operations

## Implementation evidence

- Argon2id password hashing and temporary-password force-change
- HttpOnly server-side sessions, absolute and idle expiration
- Logout/password/reset/disable session revocation
- CSRF and origin validation
- 8 roles and server-owned permission catalog
- User, role, staff, schedule and service APIs
- PostgreSQL schedule conflict serialization
- Audit events for authentication and administration
- Frontend login, refresh, logout, force-password-change and permission navigation

## Remaining limitations

- Customer account lifecycle is PLANNED for Phase 6.
- Audit log search UI is PLANNED for Phase 8.
- Browser visual acceptance was not performed.
- The default `dist` directory may have a local Windows lock/EPERM issue; the
  fresh `.test-build/phase2-final` artifact is the verified production build.
