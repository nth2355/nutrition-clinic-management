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
- AuthProvider/AuthGate dùng backend session thực tế; navigation theo permission phía server. Endpoint vẫn kiểm tra authorization và phạm vi bệnh nhân độc lập với frontend.

## Mock và API readiness

Mọi dữ liệu application demo được khởi tạo tại `mocks/app-data.ts` thay vì dữ liệu dài nằm trực tiếp trong JSX. `services/api/client.ts` đọc `VITE_API_BASE_URL`; nếu chưa cấu hình, API request thất bại có thông báo rõ ràng thay vì gọi backend giả.

## Phase 3 Task 7 clinic integration
The clinic workspace is now separated into features/clinic: Patients, Appointments, Reception, Records, shared request/form helpers, contracts/types and readable clinical content. App.tsx routes the four clinic areas to this module. Legacy demonstrations remain isolated to unimplemented areas and are marked as demo.
The existing Figma-derived sidebar/header, Button, Modal, FormField, Table, Pager, Calendar and design tokens are reused. Clinic navigation uses server-issued permissions; backend patient scope is authoritative. Async selectors retain prefilled values, stale fetch results are discarded, failed forms retain inputs, and validation errors have a focused summary and field accessibility attributes. Existing session-generation checks prevent stale requests crossing login sessions.
Calendar currently uses the existing day view with date selection, real appointment rows and server-provided available slots. Lists use server pagination. No frontend state or localStorage acts as a patient database.


## Phase 3 acceptance closure
GuardianFields reuses existing form controls for either new guardian entry or searching/linking an existing identity. Relationship-only updates omit unchanged identity. Patient measurement/record histories and publication history use server pagination; publication submissions use authoritative latest_version.
Reception supports guarded legacy reconciliation and operational linked follow-ups without clinical instructions. Record reminder actions follow current draft assignment/finalizer scope, not original creator identity.
Final browser coverage includes real API-backed scheduled/walk-in flows, shared guardian editing, profile pagination, validation focus and network failure/retry. Existing demo modules outside Phase 3 remain isolated from real authentication and clinic API flows.
