# ORM Schema Inventory

Generated from ORM metadata for Phase 1.1. Live verification completed 2026-12-28; see [LIVE_SCHEMA_VERIFICATION.json](LIVE_SCHEMA_VERIFICATION.json).

Client defaults (including UUIDs and booleans) are not server defaults. All current FK delete actions default to NO ACTION.

## foods

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| code | VARCHAR(30) | False | False | - | - |
| name | VARCHAR(150) | False | False | - | - |
| active | BOOLEAN | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: code

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## guardians

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| full_name | VARCHAR(150) | False | False | - | - |
| phone | VARCHAR(30) | True | False | - | - |
| id_document_masked | VARCHAR(30) | True | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## patients

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| public_code | VARCHAR(30) | False | False | - | - |
| full_name | VARCHAR(150) | False | False | - | - |
| birth_date | DATE | True | False | - | - |
| gender | VARCHAR(20) | True | False | - | - |
| allergy_note | TEXT | True | False | - | - |
| medical_history_note | TEXT | True | False | - | - |
| archived | BOOLEAN | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: public_code

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## payment_methods

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| code | VARCHAR(30) | False | False | - | - |
| name | VARCHAR(100) | False | False | - | - |
| active | BOOLEAN | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: code

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## permissions

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| code | VARCHAR(150) | False | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: code

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## roles

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| name | VARCHAR(100) | False | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: name

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## services

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| code | VARCHAR(30) | False | False | - | - |
| name | VARCHAR(150) | False | False | - | - |
| active | BOOLEAN | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: code

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## users

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| login_name | VARCHAR(100) | False | False | - | - |
| password_hash | VARCHAR(255) | True | False | - | - |
| active | BOOLEAN | False | False | - | ORM only |
| must_change_password | BOOLEAN | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: login_name

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## appointments

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| patient_id | UUID | False | False | patients.id | - |
| appointment_date | DATE | False | False | - | - |
| time_slot | TIME | False | False | - | - |
| reason | TEXT | False | False | - | - |
| status | VARCHAR(30) | False | False | - | ORM only |
| walk_in | BOOLEAN | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: time_slot IS NULL OR time_slot >= '08:00:00' AND time_slot <= '17:00:00'

Explicit indexes: none (PK/unique backing indexes excluded)

## audit_logs

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| actor_id | UUID | True | False | users.id | - |
| action | VARCHAR(150) | False | False | - | - |
| target_type | VARCHAR(100) | False | False | - | - |
| target_id | VARCHAR(100) | False | False | - | - |
| result | VARCHAR(50) | False | False | - | - |
| detail | TEXT | True | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## customer_accounts

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| patient_id | UUID | False | False | patients.id | - |
| user_id | UUID | False | False | users.id | - |
| active | BOOLEAN | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: user_id; patient_id; patient_id

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## nutrition_plans

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| patient_id | UUID | False | False | patients.id | - |
| title | VARCHAR(150) | False | False | - | - |
| status | VARCHAR(30) | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## patient_guardians

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| patient_id | UUID | False | True | patients.id | - |
| guardian_id | UUID | False | True | guardians.id | - |
| relationship_type | VARCHAR(50) | False | False | - | - |
| verified | BOOLEAN | False | False | - | ORM only |
| is_primary | BOOLEAN | False | False | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: patient_id, guardian_id, relationship_type

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## role_permissions

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| role_id | UUID | False | True | roles.id | - |
| permission_id | UUID | False | True | permissions.id | - |

Unique: none (named composite PK: uq_role_permission)

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## service_prices

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| service_id | UUID | False | False | services.id | - |
| amount | NUMERIC(15, 2) | False | False | - | - |
| currency | VARCHAR(3) | False | False | - | ORM only |
| effective_from | DATE | False | False | - | - |
| effective_to | DATE | True | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: amount >= 0

Explicit indexes: none (PK/unique backing indexes excluded)

## staff

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| user_id | UUID | True | False | users.id | - |
| display_name | VARCHAR(150) | False | False | - | - |
| active | BOOLEAN | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: user_id

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## user_roles

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| user_id | UUID | False | True | users.id | - |
| role_id | UUID | False | True | roles.id | - |

Unique: none (named composite PK: uq_user_role)

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## vital_measurements

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| patient_id | UUID | False | False | patients.id | - |
| recorded_by_id | UUID | True | False | users.id | - |
| measured_at | DATE | False | False | - | - |
| height_cm | NUMERIC(5, 2) | False | False | - | - |
| weight_kg | NUMERIC(5, 2) | False | False | - | - |
| note | TEXT | True | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: weight_kg > 0; height_cm > 0

Explicit indexes: none (PK/unique backing indexes excluded)

## nutrition_plan_versions

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| plan_id | UUID | False | False | nutrition_plans.id | - |
| version_number | INTEGER | False | False | - | - |
| content | TEXT | False | False | - | - |
| approved_by_id | UUID | True | False | users.id | - |
| approved_at | DATE | True | False | - | - |
| published_at | DATE | True | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## staff_schedules

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| staff_id | UUID | False | False | staff.id | - |
| work_date | DATE | False | False | - | - |
| start_time | VARCHAR(5) | False | False | - | - |
| end_time | VARCHAR(5) | False | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## visits

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| patient_id | UUID | False | False | patients.id | - |
| appointment_id | UUID | True | False | appointments.id | - |
| status | VARCHAR(30) | False | False | - | ORM only |
| arrived_at | VARCHAR(30) | True | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: appointment_id

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## follow_ups

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| visit_id | UUID | False | False | visits.id | - |
| follow_up_date | DATE | True | False | - | - |
| reason | TEXT | True | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: visit_id

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## invoices

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| invoice_number | VARCHAR(50) | False | False | - | - |
| patient_id | UUID | False | False | patients.id | - |
| visit_id | UUID | True | False | visits.id | - |
| status | VARCHAR(30) | False | False | - | ORM only |
| issued_on | DATE | False | False | - | - |
| canceled | BOOLEAN | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: invoice_number; invoice_number

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## medical_records

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| visit_id | UUID | False | False | visits.id | - |
| provider_id | UUID | True | False | staff.id | - |
| diagnosis_note | TEXT | True | False | - | - |
| care_note | TEXT | True | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: visit_id

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## medical_reminders

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| patient_id | UUID | False | False | patients.id | - |
| visit_id | UUID | True | False | visits.id | - |
| title | VARCHAR(150) | False | False | - | - |
| content | TEXT | False | False | - | - |
| approved | BOOLEAN | False | False | - | ORM only |
| published | BOOLEAN | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## nutrition_assessments

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| patient_id | UUID | False | False | patients.id | - |
| visit_id | UUID | True | False | visits.id | - |
| assessor_id | UUID | True | False | staff.id | - |
| assessment_date | DATE | False | False | - | - |
| summary | TEXT | True | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## invoice_items

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| invoice_id | UUID | False | False | invoices.id | - |
| service_id | UUID | False | False | services.id | - |
| description | VARCHAR(150) | False | False | - | - |
| quantity | INTEGER | False | False | - | ORM only |
| unit_price | NUMERIC(15, 2) | False | False | - | - |
| currency | VARCHAR(3) | False | False | - | ORM only |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: quantity > 0; unit_price >= 0

Explicit indexes: none (PK/unique backing indexes excluded)

## invoice_status_history

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| invoice_id | UUID | False | False | invoices.id | - |
| from_status | VARCHAR(30) | True | False | - | - |
| to_status | VARCHAR(30) | False | False | - | - |
| changed_by_id | UUID | True | False | users.id | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## payments

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| invoice_id | UUID | False | False | invoices.id | - |
| method_id | UUID | False | False | payment_methods.id | - |
| amount | NUMERIC(15, 2) | False | False | - | - |
| reference | VARCHAR(100) | True | False | - | - |
| status | VARCHAR(30) | False | False | - | ORM only |
| confirmed_by_id | UUID | True | False | users.id | - |
| confirmed_at | DATE | True | False | - | - |
| note | TEXT | True | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)

## prescriptions

| Column | Type | Nullable | PK | FK | Default |
|---|---|---|---|---|---|
| medical_record_id | UUID | False | False | medical_records.id | - |
| status | VARCHAR(30) | False | False | - | ORM only |
| notes | TEXT | True | False | - | - |
| id | CHAR(32) | False | True | - | ORM only |
| created_at | DATETIME | False | False | - | server: now() |
| updated_at | DATETIME | False | False | - | server: now() |

Unique: none

Checks: none

Explicit indexes: none (PK/unique backing indexes excluded)
