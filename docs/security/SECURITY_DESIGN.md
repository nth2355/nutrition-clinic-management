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
