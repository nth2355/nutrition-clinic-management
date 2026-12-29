# Requirements Traceability Matrix

| Group | Codes | Phase 1 design coverage | Implementation status |
|---|---|---|---|
| Clinic | PK01-PK09 | Patient, guardian, appointment, visit, medical record, vital, reminder entities | DESIGNED |
| Nutrition | DD01-DD11 | Assessment, food, plan, version and follow-up entities | DESIGNED |
| Administration | QT01-QT09 | User, role, permission, staff, schedule, audit and service entities | DESIGNED |
| AI Agent | AI01-AI12 | Knowledge and conversation entities remain out of physical Phase 1 scope | PLANNED/Phase 7 |
| Billing | TT01-TT12 | Price, invoice, item, payment method, payment and status history entities | DESIGNED |
| Customer Portal | KH01-KH06 | Reuse shared User and one Patient-to-CustomerAccount relationship | DESIGNED |

## Mismatches and unresolved requirements

- Detailed functional acceptance criteria for 59 codes are not available outside the code summary.
- Clinical formulas and nutritional thresholds are intentionally not invented.
- Authentication, password policy and QR behavior require Phase 2 confirmation.

## Phase 1.1 scope clarification

ORM presence is not functional implementation or live database acceptance.
Prescription line items/dosages, menus/meal items/intake tracking, nutrient composition,
patient-scoped grants, publication enforcement and immutable nutrition versions are
PLANNED. Nutrition version uniqueness/positive numbering and payment amount checks
are also PLANNED safeguards, absent from the current schema. No backend CRUD,
authentication or RBAC is IMPLEMENTED. See the Phase 1.1 report for review findings.

## Phase 2 traceability

| Requirement | Status | Evidence |
|---|---|---|
| QT01 account management | IMPLEMENTED & VERIFIED | User create/list/update/status/role/reset/revoke APIs and frontend |
| QT02 role and permission management | IMPLEMENTED & VERIFIED | Server catalog, matrix enforcement and audited permission changes |
| QT03 staff management | IMPLEMENTED & VERIFIED | Staff CRUD/list/detail/account-link APIs and frontend |
| QT04 staff schedule | IMPLEMENTED & VERIFIED | Shift create/update/cancel APIs, overlap and PostgreSQL checks |
| QT05 service management | IMPLEMENTED & VERIFIED | Service create/update/status/category APIs and frontend |
| Authentication/session/CSRF | IMPLEMENTED & VERIFIED | Argon2id, HttpOnly cookie, server sessions, logout and CSRF tests |
| Customer account lifecycle | PLANNED | QT01 rejects customer role; creation belongs to Phase 6 |
| Audit UI | PLANNED | Audit data is recorded server-side; search UI belongs to Phase 8 |
