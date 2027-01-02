# Requirements Traceability Matrix

Updated 2027-01-02. Current acceptance supersedes historical task checkpoints. Schema presence alone is not functional verification.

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


## Phase 3 acceptance

| Requirement | Status | Implementation and executed evidence |
|---|---|---|
| PK01 Patient management | IMPLEMENTED & VERIFIED | Patients/guardians API and React profile; test_clinic_patients.py; shared guardian + pagination browser |
| PK02 Appointments | IMPLEMENTED & VERIFIED | Availability, booking/state/reschedule/cancel; test_clinic_scheduling.py; simultaneous booking and scheduled browser |
| PK03 Reception | IMPLEMENTED & VERIFIED | Scheduled/walk-in, queue/assignment/idempotency, legacy reconciliation; test_clinic_reception.py and test_clinic_acceptance_fixes.py |
| PK04 Examination | IMPLEMENTED & VERIFIED | Assigned clinician workflow, findings/diagnosis/instructions, state validation; test_clinic_records.py; scheduled/walk-in browser |
| PK05 Medical records | IMPLEMENTED & VERIFIED | Versioned draft/finalization, immutable originals, traceable amendments; record/schema tests and browser publication |
| PK06 Prescriptions | IMPLEMENTED & VERIFIED | Clinician-entered header/items, validation and finalized linkage; record tests and walk-in browser |
| PK07 Follow-ups | IMPLEMENTED & VERIFIED | Shared scheduling, source links, reception operational path, reschedule/cancel; publication/acceptance tests and walk-in browser |
| PK08 Reminders | IMPLEMENTED & VERIFIED | Draft/transfer/publish/withdraw, provenance and restricted history; publication/acceptance tests and browser |
| PK09 Medical history publication | IMPLEMENTED & VERIFIED | Internal immutable snapshots, cumulative corrections, selected artifacts and version metadata; publication/acceptance tests and browser |
| DD01 Physical measurements | IMPLEMENTED & VERIFIED | Height, weight, numerical BMI, timestamp/actor, historical corrections and patient/visit scope; reception/schema tests and nurse browser |
| Patient-level isolation | VERIFIED | Unassigned, cross-patient, dual-role nurse, historical draft, revoked/closed-scope negatives on live PostgreSQL |
| Phase 3 development migration | VERIFIED | 0002 to 0003, 36 tables; preserved rows/grants, seed twice, Alembic check |
| Existing regression | VERIFIED | 124 backend tests (including 4 browser), 17 frontend tests, typecheck/build; 15 separate Phase 2 development-browser checks |

Final backend count includes unit and guarded live PostgreSQL integration tests; it is not 124 exclusively integration tests. Three development Phase 3 browser scenarios separately verify scheduled care, walk-in care and validation/network failure recovery.

## Deferred boundaries

| Area | Status / boundary |
|---|---|
| DD02–DD11 and nutritional interpretation | PLANNED; no adult BMI thresholds or invented clinical rules |
| Customer account lifecycle / customer-visible delivery | PLANNED for Phase 6; QT01 employee flow does not issue customer accounts |
| External reminders | PLANNED; internal publication does not send messages |
| Billing, AI and remaining administration/audit UI | PLANNED for their respective later phases |
| Production deployment/load/security certification | Not claimed by local Phase 3 acceptance |

Earlier Phase 1 schema-only gaps for prescription items, patient scope and clinical publication are resolved by Phase 3. Nutrition/payment safeguards outside this scope remain deferred. Detailed evidence: [Phase 3 report](../phases/PHASE_03_CLINIC_MANAGEMENT.md).
