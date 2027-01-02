# API Contract

## Implemented

| Method | Endpoint | Purpose | Request | Response | Auth |
|---|---|---|---|---|---|
| GET | `/api/v1/health` | Liveness | None | `{"status":"ok","service":"nurturecare"}` | No |
| GET | `/api/v1/health/ready` | PostgreSQL readiness | None | `{"status":"ready","database":"connected"}` or 503 | No |

### Phase 2 authentication

| Method | Endpoint | Purpose | Permission |
|---|---|---|---|
| GET | `/api/v1/auth/csrf` | Lấy CSRF token cho session hiện tại | No |
| POST | `/api/v1/auth/login` | Đăng nhập bằng tài khoản PostgreSQL | No |
| POST | `/api/v1/auth/logout` | Thu hồi session hiện tại | Authenticated |
| GET | `/api/v1/auth/me` | Trả identity, roles và permissions | Authenticated |
| POST | `/api/v1/auth/change-password` | Đổi mật khẩu và xoay phiên | Authenticated |

### Phase 2 administration

| Endpoint prefix | Scope |
|---|---|
| `/api/v1/admin/users` | Tài khoản nhân viên, trạng thái, reset mật khẩu, revoke session |
| `/api/v1/admin/roles` | Vai trò và quyền của vai trò |
| `/api/v1/admin/permissions` | Catalog permission phía server |
| `/api/v1/admin/staff` | Hồ sơ nhân viên và liên kết tài khoản |
| `/api/v1/admin/schedules` | Lịch làm việc và kiểm tra xung đột |
| `/api/v1/admin/services` | Danh mục dịch vụ |

Tất cả endpoint administration phải được kiểm tra permission phía server. Cookie session là HttpOnly; body write cần `X-CSRF-Token` và Origin hợp lệ.

## Designed, not implemented

| Method | Endpoint | Permission | Purpose |
|---|---|---|---|
| GET | `/api/v1/patients` | clinic.patient.read | Patient list |
| POST | `/api/v1/appointments` | clinic.appointment.create | Appointment creation |
| GET | `/api/v1/nutrition/plans` | nutrition.plan.read | Plan list |
| POST | `/api/v1/billing/invoices` | billing.invoice.create | Invoice creation |
| GET | `/api/v1/customer/content` | customer.content.read | Published content |

These endpoints are contracts only. They are not exposed by the Phase 1 implementation.

### Authentication session context (2026-12-30)

Successful login and me responses include session_context (public UUID). GET auth/csrf returns csrf_token and the same session_context. The UUID is a UI isolation identifier, not an authentication credential. CSRF errors do not authorize automatic write replay; a different context discards old scoped UI, while a matching context allows explicit user retry.

## Phase 3 Task 2 ? patient APIs (implemented, isolated PostgreSQL verified)
Prefix: /api/v1/clinic. All responses are no-store; writes require session cookie, allowed Origin and X-CSRF-Token.
| Method | Path | Permission / scope |
|---|---|---|
| GET / POST | /patients | clinic.patients.read / clinic.patients.manage |
| GET / PUT | /patients/{id} | scoped read / administrative manage |
| GET | /patients/duplicates | clinic.patients.manage |
| GET / POST | /patients/{id}/guardians | scoped read / administrative manage |
| PUT | /patients/{id}/guardians/{guardian_id} | administrative manage |
| GET / PUT | /patients/{id}/clinical-profile | clinic.profile.read / update plus actual open-visit assignment |

Patient create: full_name (1?150), birth_date (not future), gender (male/female/other/unknown). Server issues public_code. Update additionally requires version and archived; stale version or archive with open visits returns 409.
List: q, archived (default false), gender, limit (1?100), offset; stable name/ID ordering. Duplicate warnings match trimmed case-insensitive name and birth date; no automatic merge.
Guardian create/link uses full_name or guardian_id, relationship_type, is_primary, verified, optional phone and masked ID. Existing guardian links cannot overwrite identity. Shared guardian identity updates return 409. Only one primary; verification records actor/time, withdrawal clears current verification metadata and audits action.
Demographic responses exclude allergy/history. Assigned doctors may read/update clinical profile with version; assigned nurses read allergy only. A doctor+nurse role combination does not upgrade a nurse-only assignment. Completed or revoked assignments lose active profile access.
Errors: 401 unauthenticated, 403 missing permission, 404 outside scope/missing resource, 409 conflict, 422 validation. Existing error envelope applies.
Development activation and clinic frontend remain deferred to later Phase 3 tasks; these are isolated integration results.

## Phase 3 Task 3 ? appointment API
Prefix /api/v1/clinic. GET /appointments supports start/end, patient_id, provider_id, status, limit and offset; GET /appointments/{id} reads a scoped detail. Administrative operators see operational appointments; doctors see only their own provider assignment. Reasons are stored but excluded from the operational serializer.
POST /appointments takes patient_id, provider_id, service_id, appointment_date, time_slot, end_time, reason. PUT /appointments/{id} also requires version; patient cannot change.
POST /appointments/{id}/transition takes version and status (confirmed/canceled). Reception check-in is deferred to Task 4.
GET /availability takes provider_id, service_id, day, duration_minutes (15?240, default 30), returning start_time/end_time slots on a 15-minute grid. Availability is advisory; booking revalidates.
Writes require clinic.appointments.manage, authenticated session, CSRF, active patient/provider/service and a covering shift. Read requires clinic.appointments.read. Stale versions/overlaps/terminal edits return 409; malformed times or past dates return 422. Clinic local hours: 08:00?17:00, whole-minute intervals.

## Phase 3 Task 4 ? reception and measurements
POST /api/v1/clinic/receptions requires patient_id, verified linked guardian_id, provider_id, optional nurse_id, unique service_ids, identity_verified=true and idempotency_key; appointment_id is optional. Identical replay returns the same visit; changed payload or another open patient/service visit returns 409. Scheduled reception validates patient/provider/service and marks appointment checked_in atomically.
GET /visits supports day, status, limit/offset; operational staff see queue, clinical staff only assigned open visits. GET /visits/{id} applies scope. PUT /visits/{id}/assignment requires version/provider_id/nurse_id; in-progress reassignment requires clinic.visits.reassign. Terminal assignments are immutable; draft record provider transfers with audit while creator provenance remains.
POST /visits/{id}/transition requires version/status. Reception may queue/cancel pre-examination visits; only assigned doctor can start/complete. Completion requires finalized medical record.
POST /visits/{id}/measurements: height_cm, weight_kg (positive finite decimals fitting NUMERIC(5,2)), recorded_at (timezone-aware, not future), optional note. Corrections require supersedes_id from the same visit and correction_reason; only the latest measurement in a correction chain may be superseded.
GET /visits/{id}/measurements and GET /patients/{id}/measurements require scoped clinical measurement permission. Patient history is paginated. Returns responsible actor, timestamp, units implied by field names and numerical BMI; no pediatric interpretation.

## Phase 3 Task 5: examination records and prescriptions
All paths below use /api/v1/clinic, authenticated cookies and CSRF for mutations.
- PUT /visits/{visit_id}/record: records.write; full draft replacement with symptoms, findings, diagnosis_note, care_note. version=0 creates; subsequent writes require current version.
- GET /visits/{visit_id}/record and GET /records/{record_id}: records.read; original content, prescriptions and separate numbered amendments.
- POST /records/{record_id}/finalize: records.finalize; version required, all four clinical fields nonblank. Atomically finalizes record and its prescriptions.
- POST /records/{record_id}/prescriptions: prescriptions.write; nonempty items (medicine_name, dosage, frequency, duration, instructions), optional notes.
- GET /prescriptions/{prescription_id}: records.read and record scope.
- PUT /prescriptions/{prescription_id}: prescriptions.write; replaces draft items and notes, expected version required.
- POST /records/{record_id}/amendments: records.amend; finalizing clinician only. expected_version is latest amendment sequence (0 initially), reason required; optional corrected clinical fields, prescriptions [{prescription_id,items}], reminders [{reminder_id,title,content}]. References must belong to this record and be finalized/published.
Writes require an in-progress visit assigned to the doctor, except amendments retained by the finalizer after completion. Read access permits current assigned doctors to relevant finalized patient history and the finalizer to their own records. Nurse-only assignment never grants record access, including dual-role accounts. Unrelated resources return 404; missing permission 403; stale version or immutable/state conflict 409; invalid input 422.
Record and prescription versions are independent. Draft prescription updates do not advance the record version; finalization locks the record and finalizes all current prescriptions. Finalized originals remain unchanged; corrections are returned separately. Clinical values never enter audit payloads. These are internal endpoints, not customer publication contracts.

## Phase 3 Task 6: follow-ups, reminders and internal publication
All endpoints use /api/v1/clinic, existing authenticated session/RBAC and CSRF on writes.
| Method/path | Permission | Contract |
|---|---|---|
| GET /follow-ups | clinic.followups.manage | Upcoming pending/confirmed follow-ups, start/end date, limit/offset; finalizer or current doctor patient scope |
| POST /records/{id}/follow-up | clinic.followups.manage | Appointment fields plus instructions; source finalizer only, finalized record; patient must match source |
| GET /records/{id}/follow-up | clinic.followups.manage | Scoped source record, linked appointment and clinical instructions |
| PUT /records/{id}/follow-up | clinic.followups.manage | Same fields plus appointment version; shared rescheduling validation |
| POST /records/{id}/follow-up/cancel | clinic.followups.manage | Appointment version; shared cancellation rules |
| POST /records/{id}/reminders | clinic.reminders.write | title/content/due_date; assigned doctor on an in-progress draft record |
| GET /records/{id}/reminders | clinic.records.read | Record scope; limit/offset; other clinicians reading finalized history see only previously published reminders |
| PUT /reminders/{id} | clinic.reminders.write | Full draft replacement plus version; currently assigned doctor and active draft record scope |
| POST /reminders/{id}/publish | clinic.reminders.publish | version; record finalizer, regardless of original reminder creator |
| POST /reminders/{id}/cancel | clinic.reminders.publish | version; record finalizer; retains content and prior publication metadata |
| GET /records/{id}/publications | clinic.publications.read | Record scope, immutable version history, limit/offset; total and latest_version independent of current page |
| POST /records/{id}/publications | clinic.publications.publish | Finalizer only; expected_version, record_version, amendment_id, reason, selected prescription_ids/reminder_ids/measurement_ids |

One follow-up per source visit. Identical retry while pending/confirmed returns the existing follow-up; changed input/state returns 409. Creation of appointment, source link and audits is atomic. Operational appointment rescheduling/cancellation remains available to reception without exposing follow-up instructions; rescheduling synchronizes follow_up_date.

Publication expected_version=0 starts history; later versions require a reason. Latest amendment_id must be selected explicitly if amendments exist (409 otherwise). Corrections accumulate through that immutable amendment; source_record_version and amendment_id record the exact source. Only explicitly selected artifacts from the same record/visit/patient are accepted. Draft/canceled reminders, nonfinalized prescriptions, foreign artifacts and superseded measurements are rejected. A snapshot includes diagnosis_note, care_note, prescription clinical items, published reminder title/content/due date and selected height/weight/timestamp values (cm/kg). It excludes symptoms, findings, internal notes, allergies/history, staff notes and guardian/contact data. Every publication creates a new immutable row linked to prior_version_id. Existing snapshots do not change on amendment or reminder withdrawal.
These are internal workflows only: no customer-facing endpoint, external notification or delivery occurs.

## Phase 3 Task 7: frontend support
- GET /api/v1/clinic/options requires clinic.visits.read. Returns active eligible staff (id/name/doctor-or-nurse role), active medical services (id/name), and current_staff_id. No account credentials, login names or personnel contact information. Selection does not confer authorization; writes revalidate eligibility and scope.
- GET /api/v1/clinic/records requires clinic.records.read and actual doctor scope. Supports patient_id, limit, offset; returns id, visit_id, patient_id/name, status, version and finalized_at. Includes assigned open-visit records, relevant finalized patient history during active care, and the clinician's own finalized records after completion. An unrelated doctor gets an empty index.
Frontend uses the existing cookie/CSRF API client; 401/403 handling is unchanged. Failed requests never switch to demo responses. Clinical snapshots are previewed with cumulative corrections and explicit selected artifacts before submission; server validation remains authoritative.


## Phase 3 Task 8 acceptance additions
All paths below are under /api/v1/clinic and use existing session/CSRF guards.
- GET /guardians: clinic.patients.manage; q (minimum two characters), limit/offset. Searches name/phone and returns minimal id/full_name/phone/id_document_masked. Link an existing identity with guardian_id; unchanged identity fields are omitted when updating relationship/verification. Shared identity updates retain backend restrictions.
- POST /visits/{id}/follow-up: clinic.appointments.manage and operational visit scope; source record must be finalized. Accepts AppointmentBody, not clinical instructions; source patient must match. Returns id, visit_id and appointment only. Uses the same transaction/scheduling/conflict checks as clinician follow-up; identical retry is idempotent.
- POST /visits/{id}/reconcile: clinic.reception.manage; version, provider_id, optional nurse_id, guardian_id, unique service_ids, explicit timezone-aware nonfuture arrival_time and identity_verified=true. Only incomplete registered/waiting visits without a clinical record can resume. Preserve old arrived_at. Validate guardian, staff, service, patient and active-service conflicts. A linked appointment is locked and must be pending/confirmed/checked_in; pending/confirmed becomes checked_in atomically with audit/version. Canceled appointments cannot be resumed through reconciliation.
- Legacy registered/waiting attendance may be canceled without inventing missing clinical information; preserved historical clinical content must not be resumed as a new examination.
- GET /records/{id}/publications returns total and authoritative latest_version even on an older page. Submit that version for optimistic publication conflict checks.
- GET /records/{id}/reminders excludes unpublished drafts from another doctor's finalized-history view, but preserves historical published/withdrawn reminders.
