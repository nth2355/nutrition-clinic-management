# Database Design

## Platform

- PostgreSQL service `postgresql-x64-18`; authenticated live server and client both verified as 18.6 on 2026-12-28.
- SQLAlchemy 2 ORM.
- Alembic migration control.
- UUID primary keys.
- UTC timestamps and PostgreSQL timezone-aware DateTime fields.

## Implemented ORM foundation

The initial metadata contains 30 tables across identity, clinic, nutrition, billing, customer portal and operations.

Key table groups:

| Group | Tables |
|---|---|
| Identity | users, roles, permissions, user_roles, role_permissions |
| Administration | staff, staff_schedules, services, audit_logs |
| Clinic | guardians, patients, patient_guardians, appointments, visits, vital_measurements, medical_records, prescriptions, medical_reminders, follow_ups |
| Nutrition | foods, nutrition_assessments, nutrition_plans, nutrition_plan_versions |
| Billing | service_prices, payment_methods, invoices, invoice_items, payments, invoice_status_history |
| Customer | customer_accounts |

## Integrity

- Foreign keys protect references.
- Unique constraints protect login names, patient codes, role assignments and customer account uniqueness.
- Numeric fields use `NUMERIC(15,2)` for money.
- Positive vital and billing check constraints are included.
- Sensitive credentials are nullable at foundation level but must use password hashes during Phase 2.

## Delete policy

Clinical records, invoices and audit history are retained and should not cascade-delete. Patient or guardian deletion should use archive/revoke policies in later phases.

## Phase 1.1 integrity review (2026-12-27)

All 30 tables were reviewed against ERD, business rules and traceability. Full column,
PK, FK, nullability, defaults, checks and uniqueness inventory:
[SCHEMA_INVENTORY.md](SCHEMA_INVENTORY.md). This is static ORM evidence, not a live schema dump.

- 38 FKs; UUID keys are consistent, including three composite association PKs.
- No explicit secondary indexes. PK/unique constraints imply backing indexes on PostgreSQL;
  referencing FK columns are not automatically indexed. Add workload-specific indexes with
  a later migration after query patterns are known.
- All FK delete actions default to PostgreSQL NO ACTION. No cascading delete is configured.
  Archival/revoke workflows are PLANNED; unreferenced records can still be deleted directly.
- Money uses NUMERIC(15,2), measurements NUMERIC(5,2). Measurement ORM annotations are
  float although Numeric returns Decimal by default; align API types before CRUD work.
- UUID and boolean defaults are ORM-side; created_at/updated_at have server defaults.
  updated_at auto-update is SQLAlchemy-side, not a database trigger; timezone-aware storage
  does not enforce a UTC session timezone.
- invoices.invoice_number and customer_accounts.patient_id have redundant unique declarations;
  PostgreSQL stores one UNIQUE per duplicate column set. The two association-table UNIQUE
  declarations identical to PKs were consolidated by PostgreSQL into named composite PKs;
  ORM now matches these existing PKs. No DDL or historical revision was changed for this correction.
- Version uniqueness `(plan_id, version_number)` and positive version checks are absent.
  Payment amount, valid status transitions, schedule/price date ranges and patient consistency
  across linked appointment/visit/invoice/assessment are not enforced. These are PLANNED
  safeguards, not IMPLEMENTED rules.
- Prescription headers exist, but drug/dose line items are PLANNED. Foods have no nutrient
  composition; menus, meal items and intake tracking are PLANNED. Version headers/content
  exist; immutable snapshots and publication authorization are PLANNED.
- Customer accounts map one user to one patient. Patient-scoped grants, multi-child access,
  authentication and RBAC enforcement are PLANNED, not guaranteed by these FKs.
- Initial revision `20261227_0001` was frozen into explicit Alembic operations on 2026-12-28,
  after both local databases were verified empty and before its first application. Equivalent
  CREATE DDL and rollback order were checked. Applied history remains unchanged thereafter;
  future DDL requires supplemental revisions.

The seed now registers every mapper, uses a reserved synthetic patient code and writes its
guardian association in one caller-owned transaction. Existing `BN0001` rows are untouched;
possible orphan guardians from earlier seed runs require inspection before any cleanup.
The dynamic Role.users relationship now names User explicitly. Neither fix changes DDL.

## Live verification (2026-12-28)

PASS: 30 domain tables, 38 FKs, 15 distinct UNIQUE constraints, 6 CHECK constraints,
30 domain PKs, 46 physical indexes including Alembic. Types/nullability/server defaults,
PK/FK columns, unique/check names and index declarations match ORM; all catalog constraints
are validated. `alembic check` reports no new upgrade operations. Test rollback/upgrade
and 9 PostgreSQL integration cases pass. Full evidence (no credentials or record contents):
[LIVE_SCHEMA_VERIFICATION.json](LIVE_SCHEMA_VERIFICATION.json).

## Phase 2 migration (2026-12-29)

Revision `20261229_0002` adds `auth_sessions`, `login_throttles`, role codes,
`staff.job_title`, `staff_schedules.canceled`, `services.category`,
staff schedule indexes, normalized login-name uniqueness and PostgreSQL checks
for schedule time ranges and service categories.

No applied migration is edited or reset. Development and test databases are upgraded
by Alembic; live verification reports revision head `20261229_0002`.


## Current Phase 3 schema — verified 2027-01-02
Current development head is 20261230_0003 with 36 domain tables (excluding Alembic metadata). The Phase 1/2 counts above are historical checkpoints.
New tables: visit_services, prescription_items, medical_amendments, medical_publications. Existing clinical entities gain timezone-aware lifecycle/provenance fields and optimistic versions. Composite foreign keys protect patient/visit consistency; provider/time exclusion and active patient/service uniqueness protect concurrent scheduling and reception. Finalized records, amendments and publication snapshots have database immutability safeguards.
Development upgrade preserved existing row counts. Two seed passes preserved existing grants/revocations. Alembic check passed; isolated tests exercise rollback/re-upgrade. Evidence: [PHASE03_DATABASE_VERIFICATION.json](PHASE03_DATABASE_VERIFICATION.json).
Task 8 required no new DDL or edits to already applied migrations.
