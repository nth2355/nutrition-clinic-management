# Tiến độ dự án

Cập nhật 2027-01-02. Trạng thái hiện tại thay thế các checkpoint từng task trước đây.

| Phase | Nội dung | Trạng thái |
|---|---|---|
| 0 | Project Foundation | VERIFIED |
| 1 / 1.1 | Architecture, database và PostgreSQL acceptance | VERIFIED |
| 2 | Authentication, RBAC và QT01–QT05 | IMPLEMENTED & VERIFIED |
| 3 | Clinic Management — PK01–PK09, DD01; Tasks 1–8 | IMPLEMENTED & VERIFIED |
| 4–9 | Các phân hệ tiếp theo | PLANNED — chưa triển khai |

Task 8 đã hoàn tất: database phát triển ở revision 20261230_0003, 36 bảng nghiệp vụ; migration bảo toàn dữ liệu, seed hai lần nhất quán và không khôi phục quyền đã thu hồi. Alembic check không có schema drift.

Kết quả cuối: **124 backend tests passed, 0 failed/skipped**, gồm 4 browser tests trên PostgreSQL test riêng; **17 frontend tests passed**, typecheck/build đạt. Nghiệm thu trình duyệt trên database phát triển: **3 workflow Phase 3 đạt** và **15 kiểm tra regression Phase 2 đạt**. Không cộng trùng browser tests trong tổng pytest.

Review độc lập đã xử lý các phát hiện quan trọng; không còn blocker Critical/Important. Tài khoản tổng hợp phục vụ nghiệm thu đã bị vô hiệu hóa và thu hồi phiên; dữ liệu lịch sử/audit được giữ lại. Không reset development hoặc sửa migration đã áp dụng.

Giới hạn còn lại: warning TestClient hiện hữu, chưa đo tải của security mutation lock; build dùng thư mục artifact thay thế cho dist bị khóa. Chưa phát hành Customer Portal, thông báo bên ngoài, AI hay nghiệp vụ dinh dưỡng ngoài DD01.

Xem [báo cáo nghiệm thu Phase 3](phases/PHASE_03_CLINIC_MANAGEMENT.md) cho bằng chứng, phạm vi và giới hạn. Phase 4 chưa bắt đầu. Nhánh công việc: phase-3-acceptance; agent không tự commit/push.
