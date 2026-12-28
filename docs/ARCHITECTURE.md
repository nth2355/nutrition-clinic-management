# Kiến trúc NutriCare

## Tổng quan

Phase 1 tổ chức frontend hiện có thành cấu trúc feature-based với modular monolith làm hướng phát triển tổng thể. Giao diện Figma hiện tại được bảo toàn; thay đổi chủ yếu là vị trí file và import path.

## Cấu trúc thư mục thực tế

- `frontend/src/app/`: application composition, providers và router.
- `frontend/src/layouts/`: auth, staff và customer layouts.
- `frontend/src/layouts/staff/`: sidebar, header và workspace content shell.
- `frontend/src/features/`: ranh giới theo phân hệ nghiệp vụ.
- `frontend/src/mocks/`: dữ liệu demo, không chứa dữ liệu bệnh nhân thật.
- `frontend/src/services/`: quy tắc ứng dụng và API client.
- `frontend/src/shared/`: component, hook, type, utility, lib và constant dùng chung.
- `frontend/src/styles/`: stylesheet toàn cục.

## Luồng dữ liệu hiện tại

`Page/Component -> state trong App hoặc feature hook -> mock service -> dữ liệu phiên trong bộ nhớ`

Khi backend tồn tại, feature service nên thay đổi thành API client mà không chuyển state và giao diện sang cơ chế mới.

Chi tiết dependency direction, route và ranh giới service/mock: [Frontend Architecture](architecture/FRONTEND_ARCHITECTURE.md).

## Giới hạn bảo mật

Frontend chỉ mô phỏng vai trò, xác minh và thanh toán. Backend chưa tồn tại; mọi quyết định bảo mật thực tế phải được triển khai phía máy chủ. Không lưu mật khẩu thật, token hoặc dữ liệu y tế thật trong mock.
