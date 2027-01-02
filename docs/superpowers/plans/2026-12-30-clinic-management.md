# Phase 3 Clinic Management Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Implement and verify PK01–PK09/DD01 with real PostgreSQL workflows and scoped clinical access.
**Architecture:** Extend the clinic modular-monolith module using patient, scheduling, reception and clinical services. Reuse existing authentication, administration schedules/services, safe audit and Figma React components.
**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy, Alembic, PostgreSQL 18, React, Tailwind.
**Spec:** docs/superpowers/specs/2026-12-30-clinic-management-design.md (user approved 2026-12-30).

## Global Constraints
- No development reset, applied migration edits, automatic commits, Phase 4–9 code, real patient data or secret logging.
- Backend deny by default and patient scope on every list/detail/mutation. Admin is not a clinical bypass.
- No automated diagnosis/prescribing or adult BMI interpretation. Preserve immutable historical clinical content.
- Current workspace, branch phase-3-clinic-management; retain prior uncommitted readiness fixes.
- Native execution authorized by the user's complete-directly instruction and design approval; no repeated process approval. One independent final review.
- Existing PostgreSQL test guards remain unchanged; tests are serialized. Test commands use backend/.venv.
- Reuse existing UI components/design. No mock API fallback.

## Review Focus
- Stale identity/role/assignment while a mutation waits: recheck under mutation locks (Tasks 2–5).
- Cross-patient identifiers nested in otherwise valid bodies: composite constraints and scoped lookups (Tasks 1, 4–6).
- Concurrent shifts, booking and reception retries: DB exclusion/uniqueness, consistent parent locks, payload comparison (Tasks 1,3,4).
- Legacy rows with missing links: preserve facts, explicit operational reconciliation; no invented clinical provenance (Tasks 1,2,7).
- Published structured corrections: original artifacts immutable and exact selected amendment/version in snapshots (Tasks 5,6).

### Task 1: Clinic schema and integrity
Files: modify backend/app/modules/clinic/models.py, backend/tests/test_database.py, backend/tests/test_models.py; create backend/migrations/versions/20261230_0003_clinic_management.py and backend/tests/test_clinic_schema.py.
Interfaces: ORM Patient/Guardian/Appointment/Visit/VitalMeasurement/MedicalRecord/Prescription/MedicalReminder/FollowUp remain; add VisitService, PrescriptionItem, MedicalAmendment, MedicalPublication.
- [x] Write tests for new tables/columns, cross-patient visit/appointment and measurement links, primary guardian, prescription required values, state checks, overlapping provider bookings and immutable snapshots.
- [x] Run pytest tests/test_clinic_schema.py --tb=short: expected missing schema failures.
- [x] Implement new revision 0003 and ORM, nullable legacy additions, version counters, timezone timestamps, composite FKs, btree_gist provider/time exclusion, lookup indexes, immutable snapshot/amendment triggers. btree_gist is available and CREATE privilege verified in both DBs.
- [x] Run whole pytest suite: expected pass with updated head/table-count assertions. Migration fixture verifies upgrade/downgrade/re-upgrade.
- [x] Record tests and migration decisions in ledger; no commit.

### Task 2: Permission policy, patients and guardians
Files: create backend/app/modules/clinic/{schemas,policy,patients,router}.py, backend/tests/test_clinic_patients.py; modify auth/policy.py, api/v1/router.py, main.py and frontend auth permission navigation tests when consumed.
Interfaces: clinic_permission(code), patient_scope(db,current,patient_id,clinical=False), visit_scope(db,current,visit_id,write=False); create_patient(db,body,current)->Patient; patient_data(patient,clinical=False)->dict. Router prefix /clinic.
- [x] Add failing API tests for reception CRUD/search/pagination/duplicates/archive, guardian link/primary/verification, 401/403/customer, clinical fields excluded, doctor/nurse scoped history.
- [x] Run targeted tests: expected 404 missing routes.
- [x] Add explicit clinic permissions by role ceilings; validators, separate demographic/clinical serializers, transactions and audits. No global clinical admin grant.
- [x] Run whole suite: expected pass; revoked scope and legacy data denied or marked incomplete.
- [x] Update RBAC/API documentation and ledger.

### Task 3: Scheduling and follow-up shared service
Files: create clinic/scheduling.py, tests/test_clinic_scheduling.py; modify clinic router/schemas and administration/router.py.
Interfaces: book_appointment(db,body,current,source_record=None)->Appointment; reschedule_appointment(db,id,body,current)->Appointment; appointment_data(row)->dict; available_slots(db,provider_id,service_id,day,duration_minutes)->list.
- [x] Write failing tests for shifts/provider/service eligibility, 08:00–17:00, boundary-adjacent slots, invalid transitions, reschedule, concurrent overlap, canceled slots, shift edits that strand appointments.
- [x] Run target: expected failures before routes/services.
- [x] Implement staff-parent locking in UUID order, exclusion handling, active resource validation, appointment state machine; share safeguards with shift edit/cancel.
- [x] Run whole suite, including real concurrent booking: expected one success and one conflict.
- [x] Record contracts and ledger.

### Task 4: Reception, assignment and measurements
Files: create clinic/reception.py, tests/test_clinic_reception.py; extend clinic schemas/router/policy.
Interfaces: receive_patient(db,body,current)->Visit; assign_visit(db,id,body,current)->Visit; transition_visit(db,id,status,expected_version,current)->Visit; record_measurement(db,visit_id,body,current)->VitalMeasurement.
- [x] Test scheduled vs walk-in, identity/guardian checks, service list, identical retry vs conflicting retry, concurrent duplicate reception, queue order, assignment rules, nurse/doctor scope, BMI and append-only corrections.
- [x] Run targeted tests: expected missing API failures.
- [x] Implement patient/appointment locks, unique idempotency, matching payload, VisitService and active-service exclusion per patient, clinical scope rechecks. Do not duplicate Appointment for walk-ins.
- [x] Run whole suite: expected pass, no duplicate visit or lost correction.
- [x] Ledger and update states documentation.

### Task 5: Clinical lifecycle and prescriptions
Files: create clinic/clinical.py, tests/test_clinic_records.py; extend schemas/router.
Interfaces: save_record(db,visit_id,body,current)->MedicalRecord; finalize_record(db,record_id,version,current)->MedicalRecord; save_prescription(db,record_id,body,current)->Prescription; amend_record(db,record_id,body,current)->MedicalAmendment.
- [x] Test assigned doctor only, draft expected version, start/complete transitions, required clinician input, prescription items, finalized immutability, cross-visit access, transfer provenance/finalizer ownership, closed-visit author's residual rights.
- [x] Run target red; implement explicit state machine and row locks, immutable versions, atomic audit, structured corrections referencing existing prescription/reminder artifacts.
- [x] Run whole suite: expected pass, stale writes 409, nonauthor closed access denied.
- [x] Update dictionary/contracts and ledger.

### Task 6: Follow-ups, reminders and publication
Files: create clinic/publication.py, tests/test_clinic_publication.py; extend schemas/router/scheduling.
Interfaces: create_follow_up(db,record_id,body,current)->Appointment using Task3; save_reminder(db,body,current)->MedicalReminder; publish_reminder(db,id,version,current); publish_record(db,record_id,body,current)->MedicalPublication.
- [x] Test source relation/idempotency, shared booking conflict, draft/published/canceled reminder states, publication finalized-only/author-only, immutable numbered snapshots, redaction of internal fields and structured corrections.
- [x] Run target red; implement sequential versions under record lock, allowlisted snapshot from exact amendment and selected finalized artifacts.
- [x] Run whole suite: expected pass, no public/customer route.
- [x] Update business rules and ledger.

### Task 7: Real clinic frontend
Files: create frontend/src/features/clinic/{Clinic,Patients,Appointments,Reception,Examination,api,types}.tsx or .ts as applicable and frontend/tests/clinic-workflow.cjs; modify app/App.tsx and shared permission navigation.
Interfaces: Clinic({area:'patients'|'appointments'|'reception'|'examination'}), typed API wrappers with existing apiRequest; scoped data local to feature.
- [x] Add failing frontend behavior tests for navigation/actions and transition forms; browser acceptance starts with missing real clinic routes.
- [x] Integrate patient/guardian forms, duplicates, archive, calendar/availability/reschedule, reception queue, measurement forms, doctor records/prescriptions/corrections, follow-ups/reminders/publication.
- [x] Preserve Figma components, empty/loading/error states, accessible error summaries/dialogs, responsive layouts and same-session form retention.
- [x] npm.cmd test, npm.cmd run typecheck and fresh project-local build: expected pass. Future demo features remain labeled, never clinic fallback.
- [x] Ledger and UI review.

### Task 8: Live migration, full acceptance and documentation
Files: create backend/scripts/verify_phase3_browser.py; update docs/{architecture,database,api,security,requirements,phases} existing files, README, PROJECT_PROGRESS.md.
- [x] Run full guarded PostgreSQL regression; inspect migration and apply upgrade head to development without reset; alembic check expected no drift; seed catalog twice without restoring revocations.
- [x] Execute real synthetic scheduled and walk-in browser workflows plus unauthorized, cross-patient and invalid-state cases; capture counts and safe screenshots; revoke verification accounts afterward and retain audit.
- [x] Run all frontend regression, typecheck/build, Phase2 browser regression adapted to new head; verify keyboard and mobile/desktop.
- [x] Update traceability PK01–PK09/DD01 and A–M report with actual statuses/counts and evidence. No completion claims for unexecuted workflows.
- [x] Dispatch independent whole-change code review per requesting-code-review; resolve Critical/Important with RED/GREEN coverage and full suite.
- [x] Final diff check, preserved migration hashes, no secrets, no commit. Stop after Phase3.

## Self-review
All ten requirement codes map to Tasks2–7; constraints and negative tests map to Tasks1–8. Scheduling is shared with follow-up; no duplicate session client. Imported fixture safeguards are unchanged. Any unexpected business rule is resolved against the approved spec and logged; material unresolved decisions go to the user.

## Execution record
Design approved by user 2026-12-30. Native method follows their instruction to implement directly, incrementally in the current workspace. The existing no-auto-commit instruction overrides skill commit steps. No separate plan approval is requested for implementation decisions already authorized.

Task 8 completed 2027-01-02 on phase-3-acceptance: 124 backend passed; 17 frontend passed; typecheck/build pass; development 0003/36 tables and seed twice verified; 3 Phase 3 development browser workflows and 15 Phase 2 checks passed. Independent review resolved. No automatic commit/push or Phase 4. See the final Phase 3 report.
