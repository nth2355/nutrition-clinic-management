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

## Phase 3 Task 2 checkpoint
| Requirement | Status | Evidence / remaining work |
|---|---|---|
| PK01 patient backend | IMPLEMENTED & VERIFIED on isolated PostgreSQL | test_clinic_patients.py: create/search/filter/version/archive/duplicates, guardians, assignment/permission boundaries |
| PK01 frontend and development acceptance | PLANNED | Task 7 integration and Task 8 live development acceptance remain |
| Patient-scoped clinical profile | IMPLEMENTED & VERIFIED | Assigned doctor versus nurse, dual-role isolation, completion/revocation tests |
| PK02?PK09 and DD01 workflows | PLANNED | Schema support is not completed workflow implementation |

## Phase 3 Task 3 checkpoint
PK02 backend scheduling: IMPLEMENTED and PostgreSQL regression verified, including lifecycle, availability, conflicts, concurrent booking, provider scope and shift protection. Calendar frontend and full clinical E2E remain PLANNED. Follow-up uses the scheduling service in Task 6; no follow-up workflow is claimed here.

## Phase 3 Task 4 checkpoint
PK03 backend reception/queue/assignment and DD01 measurement recording/history/corrections: IMPLEMENTED, verified on isolated PostgreSQL. Reception supports scheduled and walk-in patients; concurrent identical replay creates one visit. Frontend and complete examination-to-publication acceptance remain pending Tasks 5?8.

## Phase 3 Task 5 checkpoint
PK04 examination, PK05 draft/finalized records and traceable amendments, PK06 clinician-authored prescriptions: backend IMPLEMENTED and VERIFIED on isolated PostgreSQL (7 tests; full backend 102 passed). Frontend and full scheduled/walk-in browser acceptance remain PLANNED. PK07-PK09 follow-up/reminder/publication workflows remain Task 6. Historical checkpoint entries above describe earlier task states.

## Phase 3 Task 6 checkpoint
| Requirement | Status | Evidence / remaining work |
|---|---|---|
| PK07 follow-up backend | IMPLEMENTED & VERIFIED | Shared scheduling, source relation, repeat request, conflicts, rescheduling/cancellation, scoped upcoming list |
| PK08 reminder backend | IMPLEMENTED & VERIFIED | Draft editing, publish/withdraw, immutable content through API, metadata and structured amendments |
| PK09 publication backend | IMPLEMENTED & VERIFIED | Finalizer-only, finalized sources, selected artifacts, explicit amendment selection, immutable redacted snapshots and concurrent version conflict |
| PK07-PK09 frontend/E2E | PLANNED | Tasks 7-8 remain; no customer portal or notification delivery |
Evidence: test_clinic_publication.py (8 tests); full backend 110 passed, 0 failed/skipped. This checkpoint supersedes earlier PLANNED entries for these backend requirements.

## Phase 3 Task 7 checkpoint — 2027-01-01
PK01-PK09 and DD01 clinic screens are IMPLEMENTED with real API integration. Patient/guardian, appointment/calendar, reception, measurement, examination/record/prescription, follow-up/reminder and publication forms reuse the existing design system and permission navigation.
Verification: 16 frontend tests; 3 live browser/API/PostgreSQL scenarios included in 115 passing backend-suite tests. Walk-in examination-to-publication, scheduled booking/rescheduling/reception/measurement, denied access and failed-form/network recovery were executed. Typecheck and production build passed.
Overall requirement acceptance remains PARTIAL until Task 8 development migration, complete scheduled workflow and final whole-phase review. Earlier PLANNED frontend checkpoints are historical and superseded here.
