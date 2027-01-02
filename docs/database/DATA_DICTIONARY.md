# Data Dictionary

## Identity

| Table | Field | Type | Nullable | Constraint | Meaning |
|---|---|---|---|---|---|
| users | id | UUID | No | PK | Shared identity |
| users | login_name | varchar(100) | No | Unique | Login name; patient code for customer accounts |
| users | password_hash | varchar(255) | Yes | - | Password hash only; plain text prohibited |
| users | active | boolean | No | Default true | Account active state |
| users | must_change_password | boolean | No | Default false | Requires first-login password change |
| roles | id/name | UUID/varchar(100) | No | PK/unique | Administrative role |
| permissions | id/code | UUID/varchar(150) | No | PK/unique | Permission code |
| user_roles | user_id, role_id | UUID | No | Composite PK/FKs | User-role assignment |
| role_permissions | role_id, permission_id | UUID | No | Composite PK/FKs | Role-permission assignment |

## Clinic

| Table | Field | Type | Nullable | Constraint | Meaning |
|---|---|---|---|---|---|
| patients | public_code | varchar(30) | No | Unique | Customer-visible patient code |
| patients | full_name | varchar(150) | No | - | Patient display name |
| patients | birth_date/gender | date/varchar | Yes | - | Demographic fields |
| patients | allergy_note | text | Yes | - | Recorded allergy information |
| guardians | id/full_name | UUID/varchar | No | PK | Guardian identity |
| patient_guardians | patient_id/guardian_id | UUID | No | Composite PK/FKs | Relationship between patient and guardian |
| appointments | patient_id, date, time_slot | UUID/date/time | No | FK/check | Scheduled appointment |
| visits | patient_id, appointment_id | UUID | patient No; appointment Yes | FK/unique appointment | Actual or walk-in visit |
| vital_measurements | height_cm/weight_kg | numeric(5,2) | No | Positive check | Height and weight history |
| medical_records | visit_id/provider_id | UUID | visit No; provider Yes | Unique visit/FK | Professional record for a visit |
| prescriptions | medical_record_id/status/notes | UUID/varchar/text | Mixed | FK | Prescription draft or status |
| medical_reminders | patient_id/title/content | UUID/varchar/text | No | - | Reminder publication state |
| follow_ups | visit_id/follow_up_date | UUID/date | Visit No | Unique visit | Follow-up schedule |

## Nutrition

| Table | Field | Type | Nullable | Constraint | Meaning |
|---|---|---|---|---|---|
| foods | code/name/active | varchar/boolean | Mixed | Unique code | Food catalog |
| nutrition_assessments | patient_id/assessment_date | UUID/date | No | FKs | Clinical nutrition assessment metadata |
| nutrition_plans | patient_id/title/status | UUID/varchar/varchar | No | FK | Patient plan header |
| nutrition_plan_versions | plan_id/version_number/content | UUID/int/text | No | FK only; version uniqueness PLANNED | Versioned plan snapshot; no service enforcement yet |

## Billing

| Table | Field | Type | Nullable | Constraint | Meaning |
|---|---|---|---|---|---|
| service_prices | amount/currency/effective_from | numeric/varchar/date | No | Amount >= 0 | Time-bounded service price |
| invoices | invoice_number/status/issued_on | varchar/varchar/date | No | Unique number | Patient invoice |
| invoice_items | quantity/unit_price/currency | int/numeric(15,2)/varchar | No | quantity > 0; unit_price >= 0 | Snapshot of billed service |
| payments | invoice_id/method_id/amount/status | UUID/numeric/varchar | No | FKs | Payment record |
| invoice_status_history | invoice_id/from_status/to_status | UUID/varchar | Mixed | FK | Auditable status transition |

## Customer and operations

| Table | Field | Type | Nullable | Constraint | Meaning |
|---|---|---|---|---|---|
| customer_accounts | patient_id/user_id/active | UUID/UUID/boolean | No | Unique both IDs | One account per patient |
| audit_logs | actor_id/action/target/result/detail | UUID/varchar/varchar/varchar/text | Actor/detail Yes | FK | Operation audit record |
| auth_sessions | user_id/token_hash/csrf_hash/expires_at/last_seen_at/revoked_at | UUID/varchar/datetime | user/token/CSRF/time No | Unique token hash | Server-side session state; no plaintext token |
| login_throttles | key_hash/attempts/window_started_at | varchar/integer/datetime | No | PK key hash | Login rate-limit buckets |

## Phase 2 administration additions

| Table | Field | Meaning |
|---|---|---|
| staff | job_title, active, user_id | Staff profile, working state and optional unique account link |
| staff_schedules | work_date, start_time, end_time, canceled | Staff working shifts |
| services | code, name, category, active | Cataloged clinic/nutrition services |

The Phase 2 migration `20261229_0002` adds session/throttle tables, role codes,
staff schedule/service fields, normalized login uniqueness and PostgreSQL constraints
for service categories and schedule time ranges.

## Live verification ? 2026-12-28

The dictionary foundation was checked against PostgreSQL 18.6 at revision 20261227_0001.
See [LIVE_SCHEMA_VERIFICATION.json](LIVE_SCHEMA_VERIFICATION.json) for every reflected
column, default, nullable flag, PK, FK, unique/check constraint and index.
user_roles and role_permissions use composite PKs named uq_user_role and uq_role_permission;
the names are historical, but these are PRIMARY KEY constraints, not separate UNIQUEs.
The application-side UUID/boolean defaults and updated_at behavior remain as documented.
Future nutrition version uniqueness and patient-access enforcement remain PLANNED.

## Phase 3 Task 5 clinical lifecycle
Schema uses revision 20261230_0003, verified on isolated PostgreSQL; no additional migration for this task.
- medical_records: visit_id unique, provider_id current assigned clinician; created_by_id original author survives transfer; finalized_by_id/finalized_at identify the finalizer. status draft/finalized, optimistic version. symptoms/findings/diagnosis_note/care_note are clinician-authored.
- prescriptions: record FK, draft/finalized status, notes, creator/finalization timestamp and independent version.
- prescription_items: medicine_name, dosage, frequency, duration, instructions are required clinician-entered text, not generated recommendations.
- medical_amendments: immutable record-scoped version, author, reason, created_at and allowlisted JSONB changes. Prescription/reminder corrections reference existing finalized/published artifacts of the same record. API validates these JSON references; they are not relational FKs.
Finalization preserves original rows through existing PostgreSQL immutability triggers. Corrections append new rows rather than editing originals. Record locks serialize amendment numbering and prescription/finalization writes; stale requests return 409.

## Phase 3 Task 6 data usage
No schema revision added; uses 20261230_0003 entities.
- follow_ups: unique visit_id and appointment_id, follow_up_date synchronized with appointment rescheduling, reason/instructions and created_by_id. Clinical instructions are absent from operational appointment responses.
- medical_reminders: record/visit/patient scope validated; draft/published/canceled, optimistic version, author, due date, published_by_id/published_at. API prevents changes to published content; withdrawal preserves it. This is application enforcement; immutable publication snapshots are additionally protected by existing database triggers.
- medical_publications: unique record/version, prior_version_id, published_by_id, created_at (publication timestamp), source_record_version, amendment_id and JSONB snapshot. Existing database triggers reject update/delete. Snapshot contains allowlisted fields and exact selected artifact IDs/versions; measurement UUID identifies an immutable measurement.


## Phase 3 acceptance additions
Current development head: 20261230_0003; 36 domain tables verified.
- visit_services: visit/patient/service associations and active attendance uniqueness; preserves requested services independently of optional appointments.
- visits: arrival_time is timezone-aware and may be null on preserved legacy rows; legacy_incomplete flags missing provenance. Reconciliation records explicit verified guardian, care team, services and actual arrival_time without overwriting old arrived_at.
- vital_measurements: recorded_at may be null for legacy entries; measured_at remains available as a date-only historical value. UI labels missing time instead of displaying Unix epoch. Corrections append records linked by supersedes_id.
- medical_reminders.created_by_id preserves original authorship; assignment controls draft edits and record finalized_by_id controls publication/withdrawal.
No extra Task 8 schema revision was needed. [Migration verification](PHASE03_DATABASE_VERIFICATION.json) records safe hashes and row-count preservation.
