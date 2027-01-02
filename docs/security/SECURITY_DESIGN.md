# Security Design

## Server-side authorization

Mọi admin endpoint có FastAPI dependency `require_permission(...)` hoặc `require_any_permission(...)`.
Frontend chỉ điều khiển điều hướng và UI; backend luôn từ chối 401/403 độc lập với client state.

## Account protections

- Không tạo tài khoản customer qua QT01.
- Không cho self role change.
- Không cho customer truy cập Back Office.
- Không cho non-admin thao tác hồ sơ linked với admin.
- Không vô hiệu hóa hoặc thay role quản trị viên cuối cùng.
- Protected roles admin/customer không cho chỉnh permission.
- Role permission thay đổi có hiệu lực ở request kế tiếp.

## Data and audit

Audit ghi actor, action, target, timestamp và outcome. Không ghi password, token, cookie, secret hoặc request body.

## Threat checks verified

- Argon2id password verification
- Generic login failure
- Account/IP throttling
- Session expiration and idle timeout
- Logout and password/session revocation
- CSRF/origin enforcement
- No sensitive password/token response
- PostgreSQL schedule conflict and constraint integrity

## Verified Phase 3 patient boundary
Role permissions are necessary but insufficient for clinical access. Assigned care-team scope is checked server-side for each resource; admin/manager roles do not grant clinical content access. Completed care closes active scope, while the finalizer retains own-record reading/amendment/publication rights.
Draft reminders follow current assigned doctor ownership; finalized historical readers do not receive unpublished reminder drafts. Operational reception/follow-up contracts omit clinical instructions. Publication creates immutable allowlisted snapshots and never activates public access.
Live tests cover cross-patient/dual-role/revocation/state boundaries, concurrent booking/reception and rollback. Security mutation locking serializes critical checks; throughput/load capacity was not measured by these functional tests.
