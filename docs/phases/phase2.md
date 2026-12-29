# Phase 2 — Handover Report

**Ngày cập nhật:** 2026-12-29  
**Trạng thái:** Phase 2 đã được triển khai; các kiểm tra backend/frontend gần nhất đều đạt.

## Phạm vi

Đã triển khai authentication và quản trị QT01–QT05: tài khoản nhân viên, vai trò/quyền,
hồ sơ nhân sự, lịch làm việc và dịch vụ. Nghiệp vụ bệnh nhân, dinh dưỡng, thanh toán,
AI Agent và vòng đời tài khoản khách hàng chưa thuộc phạm vi Phase 2.

## Authentication và bảo mật

- Mật khẩu được băm bằng Argon2id.
- Chính sách mật khẩu mới: **5–20 ký tự**, áp dụng cho bootstrap, tạo/đặt lại mật khẩu
  tạm và đổi mật khẩu.
- Đăng nhập và mật khẩu hiện tại cho phép tối đa 128 ký tự để tương thích tài khoản
  được tạo theo chính sách trước đó.
- Session phía server lưu hash token trong PostgreSQL; cookie HttpOnly, CSRF/origin
  validation và idle/absolute expiration.
- Đăng xuất, đổi/đặt lại mật khẩu và vô hiệu hóa tài khoản thu hồi session.
- Có rate limiting đăng nhập và audit log.
- Mật khẩu tối thiểu 5 ký tự làm giảm entropy; nên dùng mật khẩu dài và khó đoán.

## Quản trị và RBAC

- Backend kiểm tra permission; frontend chỉ dùng quyền để điều khiển điều hướng/giao diện.
- Hỗ trợ 8 roles: `admin`, `manager`, `receptionist`, `nurse`, `doctor`,
  `nutritionist`, `cashier`, `customer`.
- QT01 tạo tài khoản nhân viên không đồng nghĩa với tạo hồ sơ nhân sự:
  1. Tạo tài khoản trong màn hình Tài khoản.
  2. Tạo hồ sơ trong màn hình Nhân sự và liên kết tài khoản.
- Không tạo tài khoản customer qua luồng quản trị nhân viên.
- Lịch làm việc kiểm tra xung đột; dịch vụ hỗ trợ phân loại và kích hoạt/ngừng cung cấp.
- Chỉ cấp các vai trò cần thiết cho từng nhân viên.

## Database

- Migration mới: `20261229_0002`, sau baseline `20261227_0001`.
- Lần kiểm tra gần nhất ghi nhận Alembic head/current là `20261229_0002`;
  `alembic check` không phát hiện thay đổi schema chưa có migration.
- Không reset database hoặc sửa migration baseline.

## Frontend và scripts

- Frontend dùng backend thật cho authentication và administration.
- Scripts chạy local ở thư mục gốc:
  - `run-backend.cmd`
  - `run-frontend.cmd`
- Backend: `http://127.0.0.1:8100`
- Frontend: `http://127.0.0.1:8443`
- Giữ hostname `127.0.0.1` thống nhất để cookie/CORS hoạt động.
- Production build gần nhất thành công tại `.test-build/phase2-final`.
  Build chưa chạy lại sau cập nhật gần nhất về giới hạn mật khẩu.
- Thư mục `dist` từng gặp lỗi Windows EPERM; không thay đổi ACL hoặc xóa artifact bị khóa.

## Kết quả kiểm thử gần nhất

| Kiểm tra | Kết quả |
|---|---:|
| Backend pytest | 51 passed |
| Frontend workflow tests | 9 passed |
| Frontend typecheck | Passed |
| `git diff --check` | Passed |
| Alembic check | Passed ở lần kiểm tra trước cập nhật policy mật khẩu |

Backend có một cảnh báo dependency Starlette/httpx; không làm thất bại test.

## Tương tác với người dùng trong phiên

- Bootstrap admin `nth` đã được tạo thành công. Không lưu mật khẩu vào báo cáo.
- Lỗi tạo tài khoản nhân viên HTTP 422 xuất phát từ username nhập dạng email có ký tự
  `@`; backend chỉ chấp nhận chữ cái tiếng Anh, số, `.`, `_` và `-`.
- Người dùng báo đã xử lý sau khi đổi username; kết quả tạo bản ghi cuối cùng chưa
  được xác minh độc lập từ database.
- Ảnh form trước đó cho thấy đã chọn các vai trò admin, manager và doctor. Phiên sau
  cần xác nhận tài khoản mới và loại bỏ vai trò không cần thiết.
- Tài khoản nhân viên tạo từ giao diện yêu cầu đổi mật khẩu tạm ở lần đăng nhập đầu tiên.

## Việc cần xác nhận ở phiên sau

1. Kiểm tra QT01 xem tài khoản nhân viên mới đã được tạo thành công chưa.
2. Xác nhận username hợp lệ và chỉnh role đúng với công việc.
3. Nếu còn HTTP 422, xem mảng `fields` trong response của
   `POST /api/v1/admin/users`; không chia sẻ mật khẩu.
4. Chạy lại production build sau cập nhật giới hạn mật khẩu nếu cần nghiệm thu build cuối.
5. Tiếp tục dừng ở Phase 2; không tự triển khai Phase 3.

## Tài liệu liên quan

- [Báo cáo Phase 2](./PHASE_02_AUTHENTICATION_ADMINISTRATION.md)
- [Authentication](../security/AUTHENTICATION.md)
- [RBAC Matrix](../security/RBAC_MATRIX.md)
- [Security Design](../security/SECURITY_DESIGN.md)
- [API Contract](../api/API_CONTRACT.md)
- [Requirements Traceability Matrix](../requirements/REQUIREMENTS_TRACEABILITY_MATRIX.md)
