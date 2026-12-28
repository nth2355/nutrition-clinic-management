# Kiến trúc frontend

## Tổng quan

Frontend sử dụng React 19, TypeScript, Vite và Tailwind CSS v4. Giao diện Back Office và Customer Portal được giữ nguyên theo bản Figma Make hiện có. Phase 0 chuẩn hóa tổ chức mã nguồn, không thay backend hoặc thiết kế.

## Cấu trúc

```text
frontend/src/
├── app/
│   ├── providers/
│   └── router/
├── assets/
├── config/
├── features/
│   ├── billing/
│   └── customer-portal/
├── layouts/
│   ├── auth/
│   ├── customer/
│   └── staff/
├── mocks/
├── services/
│   └── api/
├── shared/
│   ├── components/
│   ├── constants/
│   ├── hooks/
│   ├── lib/
│   ├── types/
│   └── utils/
└── styles/
```

Các thư mục feature còn thiếu implementation được giữ dưới dạng README để tránh tạo module rỗng; chúng sẽ được triển khai khi có yêu cầu nghiệp vụ tương ứng.

## Trách nhiệm

- `app/`: composition root, provider, route definitions và orchestration cấp ứng dụng.
- `layouts/`: shell Back Office, Customer Portal và auth; không chứa nghiệp vụ backend.
- `features/`: state, trang và component thuộc một phân hệ nghiệp vụ.
- `shared/`: primitive UI, hook, type, utility và format dùng chung nhiều feature.
- `mocks/`: seed data và initial demo state, được ghi nhận rõ là mock-only.
- `services/`: workflow demo và API boundary. Feature không gọi `fetch` trực tiếp.
- `config/`: cấu hình ứng dụng và biến môi trường.
- `styles/`: design tokens và stylesheet toàn cục từ giao diện hiện tại.

## Dependency direction

```text
UI component/layout
  -> feature hook/logic
  -> service
  -> mock hoặc API adapter
```

Các feature không import implementation của feature khác. Shared không import mock hoặc logic chỉ thuộc một feature. Khi backend được triển khai, service API thay implementation ở `services/api/` trong khi type và luồng UI được giữ ổn định.

## Routing

- Customer routes dùng hash `#/customer/...`.
- Staff routes dùng hash `#/staff/...` để hỗ trợ refresh.
- `staffViewFromHash` ánh xạ route đã biết; route không tồn tại hiển thị trang 404.
- Protected Routes và role guards thực tế chưa được triển khai; logic role hiện tại là guard demo client-side, không phải cơ chế bảo mật.

## Mock và API readiness

Mọi dữ liệu application demo được khởi tạo tại `mocks/app-data.ts` thay vì dữ liệu dài nằm trực tiếp trong JSX. `services/api/client.ts` đọc `VITE_API_BASE_URL`; nếu chưa cấu hình, API request thất bại có thông báo rõ ràng thay vì gọi backend giả.
