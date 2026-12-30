# Phase 3 Clinic Management — Design
Date: 2026-12-30. Status: APPROVED by user on 2026-12-30, including transfer ownership and structured corrections. Phase 2 readiness verified; implementation authorized.

## Intent and boundaries
Implement PK01–PK09 and DD01 using synthetic data, existing React/Tailwind Figma components, FastAPI, PostgreSQL, SQLAlchemy/Alembic and Modular Monolith. Keep the development database, applied migrations, authentication, administration and API client. Do not implement Phase 4–9, customer access, notifications, billing, inventory or AI. No automated diagnosis, prescribing, dosing suggestions or adult BMI interpretation. No automatic commits.

## Approaches
Engineering choice: extend the existing clinic module through focused patient, operational and clinical services/routers; progressively extract the corresponding App.tsx screens. This meets the user's reuse constraint and supports incremental tests. A generic workflow engine adds unnecessary abstraction; a separate service duplicates authorization and transactions. Neither alternative is selected. No visual redesign.

## Approved patient-scope policy
The user approved: reception sees administrative identity/guardian/scheduling data only; assigned doctors see clinical data; assigned nurses see allergies and record measurements; admin/manager do not automatically see clinical content. Care-team access ends on visit completion; the authoring doctor retains read access to their own records and traceable amendments.
Implementation interpretation: current active staff/user/permission and visit assignment are checked at every request, including lists. During an open assigned visit, doctors may review relevant prior finalized history; nurses may view allergies and measurement history, never diagnosis, prescriptions or broad medical history. After completion, a doctor can read/amend/publish their own record and associated finalized content, not unrelated later records. No global patient-health access for any role.
Reception/admin/manager may create assignments to eligible active doctors/nurses. Only admin/manager may reassign an in-progress visit; the original draft creator remains in provenance, while the receiving doctor becomes the responsible draft owner through an explicit audited transfer. The doctor who finalizes becomes the record author for post-completion read/amend/publication rights; previous doctors lose that residual access unless they authored a different finalized record. Completed assignments are immutable. Customer/cashier/nutritionist have no Phase 3 clinical API rights; nutrition care belongs to Phase 4.
Missing login returns 401, absent permission 403, resources outside patient scope 404. Every mutation enforces CSRF, current server permissions, resource scope, state and version.

## Patient and guardian records — PK01
Reuse Patient, Guardian and PatientGuardian. Add server-generated unique patient codes, normalized search/name/birth-date duplicate warnings, pagination and stable ordering. Require name and nonfuture birth date, validate gender and masked identifiers. Never silently merge potential duplicates. Archive only; no physical deletion.
Link existing guardians or create synthetic guardian data transactionally. One primary guardian, no duplicate relationship, explicit verification actor/time. Do not store raw identity-document numbers. Administrative responses exclude allergy/history; a separate clinical-profile contract allows scoped doctor updates and nurse allergy reads. Guardians and clinical notes do not appear in logs.

## Scheduling and follow-ups — PK02/PK07
Reuse StaffSchedule, Service and Appointment; add provider, service, end_time and source record links. Interpret schedule dates/times in Asia/Ho_Chi_Minh; audit instants are timezone-aware. Medical appointments require active doctor account/staff and general/pediatrics/combined service. Nutrition-only services remain unavailable in this phase.
Appointment intervals are half-open and must fit one active uncanceled shift, with start < end and the current schema's 08:00–17:00 opening window. Slots are advisory; booking revalidates.
States: pending -> confirmed/canceled/checked_in; confirmed -> canceled/checked_in. Reschedule only pending/confirmed, returning pending. Terminal appointments cannot be edited.
Serialize booking/reschedule with staff row locks, locking old/new staff in UUID order. Recheck overlaps and active service/staff state transactionally. Add database safeguards for overlapping active bookings and uniqueness. Coordinate administration shift edits/cancellation with booking locks, rejecting changes that strand noncanceled future appointments. Disabling staff/service blocks new bookings and leaves existing bookings visible for operational reassignment/cancellation.
Follow-up links original visit/record to an ordinary appointment and uses the same scheduling service. One follow-up per source visit matches the existing schema. Explicit retry is idempotent, conflicting duplicate input returns 409. Reschedule/cancel reuse appointments. Authoring doctor can schedule from their record after finalization; reception can schedule operationally without reading clinical instructions.

## Reception — PK03
Appointment is planned time; Visit is attendance. Walk-ins do not require an appointment. Reception verifies patient/guardian, selects requested active services and assigns a doctor plus optional nurse.
Reuse Visit. Add arrival instant, assignment, identity/guardian verification, service links and idempotency UUID. Appointment check-in locks the appointment and returns its existing visit for identical retries. Walk-in requests require a unique idempotency key and reject changed payload under the same key. A patient/service cannot have two open visits, including concurrent requests.
States: registered -> waiting -> in_progress -> completed; registered/waiting -> canceled. Reception verifies then queues; assigned doctor starts/completes. Completion requires a finalized record. Queue uses arrival time plus ID and never exposes clinical notes.
Multiple requested services are stored in VisitService. Phase 3 medical workflows have one responsible doctor and record per visit; selected services must all be eligible medical categories. Charges and fulfillment accounting are deferred.

## Measurements — DD01
Reuse VitalMeasurement; add visit link, timezone-aware measured timestamp and explicit responsible actor. Enforce matching patient/visit, finite positive height cm and weight kg within storage precision, nonfuture timestamps and active nurse/doctor assignment.
Preserve existing measured date for legacy compatibility. BMI is numerical kg/(m*m), rounded for display only; no classification. Corrections append a measurement with supersedes link and reason instead of rewriting history. Do not add unverified extra vital signs.

## Examination, records and prescriptions — PK04/PK05/PK06
Reuse one MedicalRecord per Visit. Add draft/finalized status, author, symptoms, findings, clinician-entered diagnosis, treatment instructions, finalized metadata and optimistic version.
Only assigned doctor on an in-progress visit creates/edits a draft. Finalization requires clinician-entered symptoms/findings/diagnosis/instructions; never generate them. Finalized record and prescriptions are immutable. Append-only amendments record corrected fields, reason, author and time, preserving original and earlier amendments. Only authoring doctor may amend after completion. Approved correction rule: amendments may contain structured replacement prescription items and corrected reminder content, in addition to record text. Replacements reference the original immutable artifact and retain its exact prior version; publication uses the explicitly approved replacement version. They correct existing content, not new treatment for a later episode; new clinical care requires a new visit.
Reuse Prescription header; add PrescriptionItem with medicine, dosage, frequency, duration and instructions as clinician-entered text. Patient/visit derive exclusively from parent record. Reject empty finalized prescriptions. Finalize current draft prescriptions with the record; no pharmaceutical stock or dosage calculation.
Use row locks plus expected version to reject stale concurrent edits (409). Record mutation and safe audit event commit together; audit stores IDs/action/outcome, not clinical request bodies.

## Reminders and publication — PK08/PK09
Reminder draft/published/canceled states, due date, author and publication actor/time. Assigned doctor writes drafts; author publishes. Published contents are immutable; withdrawal/replacement retains history. Authoring doctor may publish existing drafts after visit completion; creating new care content then requires an amendment to the authored record.
Add MedicalPublication with medical_record_id, monotonically increasing version, prior version reference, reason, actor/time and immutable JSON snapshot. Existing NutritionPlanVersion is nutrition-specific and is not reused.
Only record author publishes finalized content; amendments require explicit new publication versions. Allowlist customer-prepared fields: approved diagnosis/treatment, finalized prescriptions, selected measurement values, explicitly published reminders. Exclude internal symptoms/findings, history, guardian contacts and staff notes. Snapshot references exact record amendment/version. No public or customer route is introduced.

## Schema, compatibility and transactions
Create new Alembic revision after 20261229_0002; never edit 0001/0002. Add missing columns and PrescriptionItem, VisitService, MedicalAmendment, MedicalPublication plus required indexes/constraints. Use composite relationships where patient/visit IDs coexist, unique record/visit and publication version, unique reception key and primary guardian enforcement.
Existing rows lacking provider/service/state metadata are preserved and marked legacy/incomplete, read-only until explicitly reconciled through operational UI. Do not invent clinical authors, times or patient facts in a backfill. New writes require all links.
Verify upgrade/downgrade/re-upgrade only on guarded isolated nurturecare_test; inspect schema/metadata and constraints. Apply upgrade to development after tests, without reset, then alembic check. PostgreSQL extension requirements for an exclusion constraint must be checked before choosing its migration; absent extension privileges use a constraint-trigger strategy with transaction locking, documented and concurrency-tested.

## Module and API map
Backend clinic: models.py; schemas.py; policy.py; patients.py; scheduling.py; reception.py; clinical.py; publication.py; routers for patient, operations and clinical endpoints. Exact smaller file splitting is the builder's choice. Reuse auth Identity, effective permissions, errors, pagination and audit.
API prefix /api/v1/clinic:
- patients, patients/{id}, patients/{id}/guardians, patients/duplicates, patients/{id}/clinical-profile.
- appointments, appointments/{id}, appointments/{id}/transition, availability.
- receptions, visits, visits/{id}, visits/{id}/assignment, visits/{id}/transition.
- visits/{id}/measurements, patients/{id}/measurements.
- visits/{id}/record, records/{id}/finalize, records/{id}/amendments.
- records/{id}/prescriptions, prescriptions/{id}, records/{id}/follow-up.
- reminders, reminders/{id}, reminders/{id}/publish, records/{id}/publications.
All list routes use bounded pagination/date windows and stable ID tie-breakers. Writes use version/idempotency contracts where required. Clinical serializers and operational serializers are separate allowlists. Permission catalog contains explicit clinic actions and role ceilings; admin is not an automatic superset of clinical permissions.

## Frontend and interaction
Extract features/clinic incrementally. Reuse existing patient list/profile, calendar, reception queue and examination Figma layouts; shared controls, sidebar, colors and typography remain.
Flow: patient -> appointment or walk-in -> reception -> measurement -> examination -> record/prescription -> finalize -> follow-up/reminder -> publication -> completion.
Each screen uses actual API data with explicit loading, empty, permission, validation and server-error states; no mock fallback. Forms retain input on validation/CSRF errors for the same session, reset on login-context change, block duplicate submit and include accessible labels/error summaries. Confirmation before cancel/finalize/publish. Keyboard dialogs and desktop/mobile layout checks required. Future-phase demo screens remain clearly marked.

## Verification and delivery
TDD for behavior. Live isolated PostgreSQL tests: patients/guardians, scoped lists/details, invalid/cross-patient links, scheduling/shift integrity, concurrent double booking, duplicate reception, measurements, all state transitions, draft/finalized immutability, prescriptions, follow-ups, reminders/publications, rights revocation, rollback and audit.
Real-browser synthetic acceptance: scheduled patient through publication; walk-in through completion. Include wrong-role, invalid-state and cross-patient failures, form errors, navigation, keyboard and responsive behavior. Run all existing tests, frontend typecheck and production build; record passed/failed/skipped separately for unit, live integration and browser checks.
Update existing database/ERD/business rules/API/RBAC/traceability/architecture/progress documents and Phase 3 A–M report. Mark only executed verified workflows VERIFIED. Remaining policy choices identified by builder review must be resolved before coding. Stop after Phase 3.

## Builder-check disposition
The independent builder check asked who owns a transferred draft and whether amendments cover prescriptions/reminders. The proposals above resolve both: creator provenance is retained, finalizer owns the finalized record; corrections are structured immutable replacement versions. The user approved both decisions on 2026-12-30.
