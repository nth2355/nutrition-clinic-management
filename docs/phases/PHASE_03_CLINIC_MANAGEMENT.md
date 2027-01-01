# Phase 3 — Clinic Management
Updated: 2026-12-30. Status: PLANNED — Phase 2 readiness blockers resolved; clinic implementation not started.

## A. Executive Summary
Phase 2 readiness has been reverified after authentication fixes. This does not constitute Phase 3 acceptance. No Phase 3 product code or migration has been introduced. The clinic design is proposed in [the design document](../superpowers/specs/2026-12-30-clinic-management-design.md).

## B. Skills Applied
Superpowers brainstorming, systematic-debugging, TDD, code review and verification-before-completion were applied to analysis and readiness remediation. Writing-plans will produce the executable clinic plan after design approval. UI/UX Pro Max was used for form feedback and preservation guidance. No new clinic UI was implemented.

## C. Architecture and Decisions
The user approved patient-scoped access: reception operational only; assigned doctor clinical; assigned nurse allergies/measurements; admin/manager not automatically clinical. Active care access ends on visit completion; authoring doctors retain own records and traceable amendments.
Proposed implementation extends existing clinic entities and components, not a rewrite. Detailed lifecycle, API, migration and UI decisions are in the design document.

## D. Database and Migrations
Fresh PostgreSQL-backed backend suite completed: 57 passed, 0 failed, 0 skipped. This is a combined unit/integration count; the suite includes guarded live PostgreSQL tests, not 57 exclusively integration tests.
Development Alembic current: 20261229_0002 (head). Alembic check: No new upgrade operations detected. No new schema changes or development reset in this remediation.
Phase 3 upgrade/rollback and clinical schema tests remain PLANNED.

## E. Functional Coverage
PK01–PK09 and DD01: PLANNED, not implemented or verified. Existing clinic models and demo UI are not counted as delivered workflows.

## F. API Implementation
Authentication readiness fixes are VERIFIED:
- Password change locks the user, refreshes/locks the originating session and rechecks active identity before rotating credentials.
- Login and me calculate effective permissions within server-owned role ceilings, preserving deliberate revocation and denying unknown/excessive legacy grants.
- Identity and CSRF responses include a public session_context UUID. It is not a bearer credential; authentication still requires the HttpOnly cookie and valid CSRF.
Clinic API implementation is PLANNED.

## G. Frontend and UI/UX
VERIFIED authentication remediation:
- No automatic CSRF mutation replay.
- CSRF and pending results are bound to the displayed login context.
- Different login context remounts the scoped UI and discards old forms/data.
- Same context CSRF rotation preserves unsaved form values, blocks interaction while checking identity and requires explicit retry with visible feedback.
Clinic screens remain demo; real clinic integration and comprehensive Figma acceptance are PLANNED.

## H. Security Verification
The original revocation race was reproduced by deterministic interleaving on live PostgreSQL before the fix (3 failing cases: revoke, disabled user, disabled staff), then passed. This injects another committed transaction at the race boundary; it is not a claim of a threaded password-race stress test.
Legacy excessive/unknown role grants reproduced in two failing tests, then passed with the ceiling fix.
Real browser cross-account test proved stale input does not create an account after shared-cookie identity changes.
Review found same-account CSRF rotation destroyed unsaved forms. New browser regression failed before the correction and passed afterward.
Independent read-only follow-up review found no remaining critical/important issue in the reviewed fix. Review was static; execution evidence below was collected separately.

## I. End-to-End Verification
Phase 2 browser harness: 15 checks passed, 0 failed. Includes live readiness HTTP 200; login/refresh/logout; no token web storage; cross-account stale form rejection; same-account form retention/manual retry; temporary-password change; real account/staff/schedule/service persistence; permission navigation; customer boundary; backend outage fails closed.
Synthetic development accounts are disabled, sessions revoked and password hashes/roles cleared afterward; audit history retained. Desktop/mobile screenshots are artifacts, not a claim of full pixel-perfect Figma or accessibility acceptance.
Phase 3 scheduled-patient and walk-in clinical E2E workflows: NOT RUN.

## J. Test Results
Fresh 2026-12-30 commands:
- backend: python -m pytest -p no:cacheprovider --tb=short — 57 passed, 0 failed, 0 skipped, 11.85s.
- frontend: npm.cmd test — 12 passed, 0 failed, 0 skipped.
- npm.cmd run typecheck — passed.
- npm.cmd run build -- --outDir .test-build/readiness-20261230 — passed with local API configuration.
- RUN_DEVELOPMENT_BROWSER_TESTS=1 python -m scripts.verify_phase2_browser — 15 passed, 0 failed.
- alembic current and alembic check — head 0002, no drift.
One existing Starlette TestClient/httpx deprecation warning remains. Default dist lock/EPERM was not retested; a fresh project-local artifact directory was used.

## K. Acceptance Checklist
- [x] Phase 2 readiness blockers repaired and regression verified.
- [x] User-approved patient access policy recorded.
- [x] Required skills loaded and applied to work performed.
- [ ] Detailed Phase 3 design approved and implementation plan completed.
- [ ] PK01–PK09/DD01, migrations and real clinic frontend implemented.
- [ ] Patient isolation and scheduled/walk-in clinic E2E verified.
- [ ] Final Phase 3 traceability, documentation and acceptance complete.

## L. Outstanding Issues
Phase 3 remains PLANNED pending design review/approval and implementation. Minor preexisting schedule cancellation response freshness/stable ordering and legacy password rehash policy compatibility are recorded for focused follow-up; no overlap bypass was demonstrated by review. Existing password length policy is unchanged.
No automatic commit or deployment was performed.

## M. Phase 4 Readiness
NOT READY: Phase 3 is not implemented or accepted. No Phase 4 work started.

## Latest Task 2 acceptance checkpoint

Task 2 COMPLETE within backend scope. Patient and guardian APIs, active-assignment clinical profile and dual-role isolation verified. Full backend suite: 83 passed, 0 failed, 0 skipped (28.80s), including 15 patient API tests; one existing TestClient deprecation warning. API contract, RBAC and traceability updated. Earlier readiness-only sections describe the previous checkpoint and are superseded by this entry. Migration 0003 tested only on isolated PostgreSQL; development upgrade, clinic frontend and end-to-end acceptance remain pending. No Task 3 work or automatic commit in this task.

## Task 3 acceptance checkpoint
Appointment APIs and availability implemented; shift edit/cancellation protects existing bookings. Full backend regression: 89 passed, 0 failed, 0 skipped (34.27s), including 6 scheduling tests and simultaneous booking. PostgreSQL isolated-test evidence only; no development migration or frontend/E2E completion claimed. No automatic commit, no Task 4 implementation.

## Task 4 acceptance checkpoint
PK03 reception and DD01 measurement backend implemented. Six PostgreSQL integration tests cover scheduled/walk-in attendance, identical concurrent reception, changed-payload conflict, care-team access, assignment/state validation, corrections and cross-visit/closed-visit denial. Entire backend: 95 passed, 0 failed, 0 skipped in 38.88s; one existing TestClient deprecation warning. No frontend or full clinical E2E claim. Record finalization belongs to Task 5; completion currently requires an existing finalized record. Development migration remains deferred.

## Task 5 acceptance checkpoint
Clinical examination drafts, clinician-authored prescription items, atomic finalization and structured immutable amendments: IMPLEMENTED and VERIFIED on isolated PostgreSQL. Seven Task 5 tests cover lifecycle/complete, stale versions, transfer provenance, finalizer rights, dual-role nurse isolation, cross-scope denials, required input, reminder corrections and concurrent writes. Initial target run: 3 failed before routes existed; after implementation: 3 passed. Expanded full backend run: 102 passed, 0 failed, 0 skipped in 47.91s, one existing Starlette TestClient deprecation warning. Existing database migration safety guards remain unchanged. No new migration or development upgrade, no frontend changes, no commit. Whole-phase review and browser acceptance remain Task 8. Task 6 follow-ups/reminders/publication is next; Phase 3 is PARTIAL, not accepted.

## Task 6 acceptance checkpoint
PK07 follow-up, PK08 reminders and PK09 internal publication backend: IMPLEMENTED and VERIFIED on isolated PostgreSQL. Eight new tests cover retry/content conflict, scheduling conflict, source patient validation, reschedule/cancel/upcoming listing, operational redaction, draft/published/canceled reminders, closed-visit rules, selected artifacts, structured corrections, version conflicts, concurrent publication and rollback after booking. Initial RED: 4 failed for missing endpoints; first GREEN: 4 passed. Expanded run exposed missing upcoming list (1 failed, 7 passed); added scoped list. Final full backend: 110 passed, 0 failed, 0 skipped in 56.54s; one existing TestClient deprecation warning. No schema change; existing isolated migration guards retained. API/rules/dictionary/RBAC/traceability updated. Frontend, development migration, whole-branch review and browser acceptance remain Tasks 7-8. No external notification, public/customer endpoint, automatic commit or Phase 4 work.

## Task 7 acceptance checkpoint — 2027-01-01
**IMPLEMENTED & VERIFIED within Task 7 scope.** Clinic frontend uses real cookie/CSRF APIs for patients/guardians, clinical profiles, appointments/availability, reception/assignment, measurements/corrections, records/prescriptions, follow-ups, reminders, amendments and publication. Four clinic navigation entries use server-issued permissions. Existing Figma-derived layout/components/styles are reused; no mock fallback.

Superpowers executing-plans/TDD/systematic-debugging/verification workflows and installed UI/UX Pro Max guidance were applied. Reproduced and fixed missing accessible select names, lost prefilled async selection during rescheduling, missing field-level validation attributes, stale demo labeling and incorrect publication preview of amended artifacts. A remaining browser-test race clicked sidebar reception during a list reload; fixed by locating the action within the patient appointment row. Published/amended clinical data is rendered with readable labels rather than raw JSON.

### Executed verification
| Check | Result |
|---|---|
| Entire backend pytest suite | **115 passed, 0 failed, 0 skipped**, 76.40s |
| Included browser/API/PostgreSQL tests | **3 passed** (included in 115, not additional) |
| Frontend Node regression/contract tests | **16 passed, 0 failed, 0 skipped** |
| TypeScript typecheck | PASS |
| Production build | PASS: frontend/.test-build/task7-20270101 |
| Visual review | Desktop 1366x900 and mobile 390x844; shared design preserved, no document-level horizontal overflow in tested screens |

One pre-existing Starlette TestClient deprecation warning remains. Browser tests use local ephemeral HTTP servers, real authentication/API and the isolated PostgreSQL fixture with existing safety guards. Synthetic data only. The interrupted earlier sandbox run left fixture data; cleanup was restricted to the verified isolated test database and exact fixture users/seed patient before rerunning. No development reset or safety-guard relaxation.

Browser evidence (backend/tests/test_clinic_browser.py):
1. Walk-in: create patient and verified guardian -> reception -> doctor examination -> prescription/reminder -> finalize -> complete -> publish reminder -> follow-up -> amendment -> publication preview/publication -> refresh and retained record access.
2. Scheduled: create and confirm appointment -> reschedule with retained patient/provider selection -> reception -> nurse measurement -> nurse denied examination and unrelated doctor sees no assigned clinical records.
3. Error handling: invalid future birth date rejected by real API, focused accessible error summary, input retention and correction; injected network failure shows error and no demo rows, retry restores real data.

Artifacts: frontend/.test-build/clinic-task7/desktop.png and mobile.png. Tests require installed browser extra, Chrome and frontend dependencies. Build uses a fresh project artifact directory; no ACL changes or deletion outside project artifacts.

### Acceptance boundary
Task 7 is complete. No new migration or development upgrade in this task. **Phase 3 remains PARTIAL pending Task 8**: development migration/schema verification, complete scheduled and walk-in acceptance on development data, broader security/whole-branch review and final Phase 3 acceptance. The scheduled browser test above stops after measurement/permission checks; it is not claimed as the full scheduled examination-to-publication acceptance. No automatic commit, deployment, customer portal activation, external notifications or Phase 4 work.
