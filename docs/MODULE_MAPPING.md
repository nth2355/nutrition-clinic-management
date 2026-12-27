# Ánh xạ module và trạng thái

| Module | Mã yêu cầu tham chiếu | Route/diện hiện tại | Feature/Page hiện tại | Trạng thái |
|---|---|---|---|---|
| Clinic | PK01–PK09 | Staff app, sidebar Bệnh nhân/Lịch khám/Tiếp nhận/Khám bệnh | `frontend/src/app/App.tsx` | Partial/Mock/Demo |
| Nutrition | DD01–DD11 | Dinh dưỡng, Tăng trưởng, Tư vấn | `frontend/src/app/App.tsx` | Partial/Mock/Demo |
| Administration | QT01–QT09 | Nhân sự, Báo cáo, Cài đặt | `frontend/src/app/App.tsx` | Partial/Mock/Demo |
| AI Agent | AI01–AI12 | AI Agent | `frontend/src/app/App.tsx` | Partial/Mock/Demo |
| Billing | TT01–TT12 | Thanh toán, Tài khoản khách hàng | `frontend/src/features/billing/` | Mock/Demo |
| Customer Portal | KH01–KH06 | `#/customer/login` | `frontend/src/features/customer-portal/Portal.tsx` | Mock/Demo |

Các luồng có nút và dữ liệu mẫu được xem là Demo nếu chưa có persistence, API hoặc xác thực máy chủ.
