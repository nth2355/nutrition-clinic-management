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
