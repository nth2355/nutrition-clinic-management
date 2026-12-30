# Phase 2 — Authentication, RBAC & Administration

**Status:** IMPLEMENTED & VERIFIED

## Scope

Implemented server-side authentication, RBAC, account/staff/schedule/service administration
and audit infrastructure for QT01–QT05. Customer account lifecycle, QR access, clinical
care, billing and AI Agent remain out of scope.

## Verification

- Backend: 57 passed, 0 failed, 0 skipped (2026-12-30)
- Frontend tests: 12 passed, 0 failed, 0 skipped
- Frontend typecheck: passed
- Production build: passed to `.test-build/readiness-20261230`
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
- Real browser harness: 15 checks passed, including same-account and cross-account multi-tab regressions. Full visual/accessibility acceptance is not claimed.
- The default `dist` directory may have a local Windows lock/EPERM issue; the
  fresh `.test-build/readiness-20261230` artifact is the verified production build.

## Readiness remediation, 2026-12-30

Session revocation/password rotation, legacy permission ceilings and cross-account stale forms were fixed with failing-then-passing regression coverage. Same-account CSRF invalidation now retains unsaved forms and requires explicit retry. Independent follow-up review has no remaining critical/important finding in the reviewed fixes. Detailed evidence and limits: [Phase 3 readiness report](PHASE_03_CLINIC_MANAGEMENT.md).
