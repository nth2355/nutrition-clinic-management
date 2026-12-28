# Phase 1.1 ? Database Verification & Acceptance

Verification date: **2026-12-28**. Overall: **PASS ? Phase 1 database foundation accepted**.
The PostgreSQL blockers recorded on 2026-12-27 are resolved by live checks below.
**Phase 2 has not been started.** Acceptance covers the existing 30-table foundation,
not future clinical CRUD, authentication, RBAC or production deployment.

The workspace moved to `D:\H? TH?NG QU?N L? PH?NG KH?M DINH D??NG TR? EM\nutrition-clinic-management`.
The old workspace path no longer exists. Commands ran from the relocated backend/frontend directories.
Credentials and complete connection URLs are excluded from this report and schema evidence.

## A. PostgreSQL Environment

| Criterion | Status | Actual evidence |
|---|---|---|
| Service | PASS | postgresql-x64-18 Running |
| Server version | PASS | Authenticated SQL returns 18.6 |
| Client connection | PASS | psql -X -w with process-local connection environment; SELECT returns nurturecare, 18.6, 1 |
| SQLAlchemy | PASS | Authenticated connections to nurturecare and nurturecare_test |
| Database roles | PASS | Both configured roles are non-superuser owners of their respective databases |
| Test role isolation | PASS | Safety preflight rejects superuser/createdb/createrole and development database ownership |
| Python | PASS | Existing Python 3.12 virtual environment |

No database was deleted; no PostgreSQL authentication configuration was changed.

## B. Database Configuration

- **PASS**: local backend/.env supplies DATABASE_URL and TEST_DATABASE_URL; reset opt-in is configured.
- **PASS**: backend/.env is Git-ignored and not tracked. .env.example retains placeholders.
- **PASS**: development database is nurturecare; the separate disposable test database is nurturecare_test.
- **PASS**: authenticated psql, SQLAlchemy, Alembic and FastAPI readiness all work.
- Existing databases and roles were reused; no new roles, password changes or privilege changes were needed.

## C. Migration Results

Before modifying the initial migration, both configured databases were inspected: no user
relations and no Alembic version table/revision existed. The initial migration was therefore
frozen **before its first application to these databases**. Runtime imports of application
models were replaced with explicit Alembic create/drop operations for the same 30 tables.
Offline CREATE definitions were compared before/after (ignoring constraint ordering), and
reverse dependency drop order was unchanged. The revision remains `20261227_0001`.
No already-applied migration was edited. Future DDL must use new revisions.

| Command / operation | Status | Result |
|---|---|---|
| alembic current before upgrade | PASS | No revision |
| alembic heads | PASS | 20261227_0001 (head) |
| alembic upgrade head ? development | PASS | 30 domain tables plus alembic_version created |
| alembic current after upgrade | PASS | 20261227_0001 (head) |
| alembic check | PASS | No new upgrade operations detected |
| Test database upgrade ? downgrade ? upgrade | PASS | Executed by guarded integration fixture |
| Cleanup after test suite | PASS | Test database has no user relations remaining |
| Baseline independence regression | PASS | Changing live Base.metadata does not change migration SQL |

The first live schema comparison exposed two redundant ORM UNIQUE declarations on
user_roles and role_permissions. PostgreSQL merged each with the identical composite PK,
using the supplied constraint name. ORM metadata now declares those actual named PKs.
This required no DDL or additional revision and did not change the applied baseline.
The initially failed schema check was rerun successfully after this correction.

## D. Schema Integrity Review

**PASS**: all 30 domain tables checked against live PostgreSQL. Evidence is saved in
[LIVE_SCHEMA_VERIFICATION.json](../database/LIVE_SCHEMA_VERIFICATION.json).

- Table/column sets, types, nullability and server defaults match; Alembic metadata diff is empty.
- Primary-key columns and explicitly named PKs match.
- All 38 foreign keys match source/target columns; delete behavior is NO ACTION.
- 15 distinct UNIQUE constraints and all 6 CHECK names match ORM declarations.
- 30 domain PKs plus the Alembic version PK; 46 physical indexes including the Alembic index.
  No explicit non-constraint secondary indexes exist. All catalog constraints are validated.
- PostgreSQL 18 also reports 174 NOT NULL constraints, including the Alembic version column.
- UUID keys, NUMERIC(15,2) money and NUMERIC(5,2) measurements are reflected in the saved schema.
- Live violation tests verify SQLSTATE 23505 (PK/unique), 23503 (FK), 23514 (check),
  and 23502 (not-null), with transaction rollback independently verified.

The dictionary, business rules, ERD, ORM and requirements coverage were reviewed in the
initial audit. Remaining design limitations stay **PLANNED**, not IMPLEMENTED:
prescription line items/doses, nutrient composition, menus/intake tracking, patient-scoped
grants, publication/immutability enforcement, version uniqueness/positive numbering,
payment amount/status rules, schedule/date ranges and cross-entity patient consistency.
These are future feature safeguards, not claims about this accepted foundation.
See [DATABASE_DESIGN.md](../database/DATABASE_DESIGN.md) for retained details.

## E. Seed Data Results

**PASS**: scripts.seed_dev.main ran twice sequentially on nurturecare. Full row snapshots
(including IDs and timestamps) from all 30 tables were compared internally; second run
produced no changes. Only aggregate counts are recorded here.

| Table | After first run | After second run |
|---|---:|---:|
| roles | 8 | 8 |
| services | 3 | 3 |
| patients | 1 | 1 |
| guardians | 1 | 1 |
| patient_guardians | 1 | 1 |
| users | 0 | 0 |

Other domain tables remain empty. The synthetic DEMO-PHASE11 patient has exactly one
valid guardian association. No real patient records or passwords were inserted.
Existing development data was not reset. The separate live seed integration test also passed.

## F. Integration Testing Results

Final command: `.\.venv\Scripts\python.exe -m pytest -rs -p no:cacheprovider --tb=short`

**PASS: 15 passed, 0 failed, 0 skipped.** This includes all 9 live PostgreSQL cases and
6 non-destructive regression cases. Tests cover live connection/revision/schema,
PK/unique/FK/check/not-null violations, transaction rollback, repeated seed consistency,
health/readiness with a real PostgreSQL session, health/OpenAPI/CORS, readiness failure
503 without sensitive logs, mapper configuration and frozen baseline independence.

Safety guards were retained: exact local nurturecare_test name, no URL query overrides,
explicit reset opt-in, empty database preflight, nonprivileged owner role and no ownership
of nurturecare. Only the test schema created by the fixture was rolled back/cleaned.
Development remained at head with its seed data intact after testing.

**PASS**: actual Uvicorn startup on temporary local port 18111, with its normal database
configuration and without dependency overrides. Health, readiness and OpenAPI returned
HTTP 200. Readiness body was `{status: ready, database: connected}`. Frontend-origin
CORS and OPTIONS preflight returned the expected allow-origin header. Temporary server stopped.

One non-failing dependency warning remains: Starlette deprecates its httpx TestClient
integration. Alembic path_separator=os was added to remove its legacy path-splitting warning.

## G. Frontend Regression Results

| Check | Status | Result |
|---|---|---|
| npm.cmd run typecheck | PASS | No TypeScript errors |
| npm.cmd run build (default dist) | FAIL ? environment | Windows EPERM while unlinking old dist/assets CSS |
| npm.cmd run build -- --outDir .test-build/phase11-20261228 | PASS | Production build, 34 modules; JS/CSS emitted |
| npm.cmd test | PASS | 5/5 workflow tests |
| Backend HTTP connectivity / CORS for frontend origin | PASS | Health, readiness, OpenAPI and preflight |
| Interactive browser / visual Figma comparison | NOT VERIFIED | No browser visual session in this run |

The same production configuration built successfully into a fresh Git-ignored output directory.
No frontend source, UI layout or Figma configuration was changed in this continuation.
Old dist artifacts and filesystem ACLs were left untouched. The default-output permission issue
is a local artifact maintenance item, not a PostgreSQL or compilation blocker.

## H. Acceptance Checklist

| Definition of Done | Status |
|---|---|
| PostgreSQL authenticated connection | PASS |
| DATABASE_URL configured safely | PASS |
| nurturecare database established | PASS |
| Initial baseline frozen before first local application | PASS |
| Alembic upgrade head live | PASS |
| Actual schema consistent with ORM | PASS |
| Rollback/upgrade on isolated test database | PASS |
| Database constraints tested | PASS |
| Seed committed twice and consistency verified | PASS |
| PostgreSQL integration tests | PASS ? no skips |
| Health HTTP 200 | PASS |
| Readiness HTTP 200 with PostgreSQL ready | PASS |
| Backend regression tests | PASS ? 15 tests |
| Frontend regression | PASS ? fresh output build and 5 workflow tests; default dist caveat above |
| Documentation updated | PASS |
| No serious errors in verified database foundation | PASS |
| Database foundation eligible for later Phase 2 work | PASS ? Phase 2 NOT STARTED |

## I. Outstanding Issues

No PostgreSQL acceptance blockers remain.

Nonblocking follow-ups: resolve local permissions/locks on old frontend/dist artifacts before
reusing that output directory; track the TestClient dependency deprecation; perform browser
visual comparison when a UI acceptance session is needed. The future schema/business rules
listed in section D remain PLANNED and must use new migrations as needed. No authentication,
RBAC, CRUD business implementation or production deployment was performed here.

## J. Phase 2 Readiness

**PASS for Phase 1 foundation acceptance.** Live PostgreSQL connection, migration,
rollback, schema comparison, seed consistency and integration tests have all passed.
**Phase 2 remains unstarted**, as requested. This acceptance does not certify production
security, complete business workflows or future feature coverage.
