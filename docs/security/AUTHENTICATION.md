# Authentication

## Thiết kế

Phase 2 sử dụng server-side session lưu trong PostgreSQL và một random session cookie:

- Session token là chuỗi random 256-bit, không lưu plaintext vào database.
- Chỉ SHA-256 digest của token và CSRF token được lưu server-side.
- Cookie là HttpOnly, `SameSite=Lax`, Path `/`.
- Cookie dùng tên `__Host-nurturecare_session` và thêm `Secure` trong production.
- Absolute expiration là 8 giờ; idle timeout là 30 phút.
- Logout, reset mật khẩu, đổi mật khẩu, vô hiệu hóa tài khoản hoặc staff inactive đều thu hồi session.
- Đăng nhập tạo session mới và thu hồi session anonymous trước đó để chống fixation.

## Mật khẩu

- Argon2id với thư viện `argon2-cffi`.
- Độ dài 5–20 ký tự cho mật khẩu mới, tài khoản bootstrap và mật khẩu tạm.
- Chính sách ngắn hơn làm giảm entropy; production nên cân nhắc độ dài tối thiểu cao hơn.
- Tài khoản mới dùng mật khẩu tạm và `must_change_password=true`.
- Không lưu hoặc ghi log plaintext, hash hoặc session secret.

## CSRF và origin

- GET `/auth/csrf` tạo CSRF token cho anonymous hoặc authenticated session.
- Write request gửi `X-CSRF-Token`.
- Origin hoặc Referer phải thuộc danh sách origin được cấu hình.
- Production bắt buộc HTTPS và từ chối origin HTTP.

## Multi-tab session isolation (verified 2026-12-30)

Identity and CSRF responses include a public session_context UUID, never the cookie secret. The client binds CSRF/pending responses to it and does not replay failed writes. A changed context remounts account-scoped UI. Same-context CSRF rotation retains form input and requests manual retry after identity verification; interaction is blocked during verification. Password rotation refreshes and locks its original session after acquiring the user lock, rechecking revocation, expiry and active identity.
