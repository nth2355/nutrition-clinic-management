# Báo cáo refactor Phase 1

## Hiện trạng ban đầu

- Mã nguồn được đặt rải rác ở thư mục gốc: `App.tsx`, `main.tsx`, `demo.ts`, `ui.tsx`, `index.css`.
- Feature thanh toán nằm trong `src/features/payments`; cổng khách hàng nằm trong thư mục viết sai chính tả `costumer`.
- App import cổng khách hàng theo đường dẫn `features/customer/Portal`, không khớp cấu trúc trên đĩa.
- Workflow và component feature import đường dẫn demo/UI cũ không còn đúng.
- Vite config import bắt buộc `.figma/make/site.json`, nhưng file này không tồn tại trong workspace.
- Không có lockfile hoặc node_modules trước audit.
- Không có Git metadata để đối chiếu diff hoặc snapshot commit.

## Thay đổi đã thực hiện

- Di chuyển frontend thành workspace `frontend/`.
- Thêm app router/providers, layouts, API service và shared domain structure.
- Tách sidebar/header và workspace guard ra khỏi `App.tsx` thành staff layout components.
- Tách `SectionTitle` và `Person` ra shared UI primitives.
- Chuẩn hóa tìm kiếm bằng shared utility `matchSearchText`.
- Di chuyển application vào `src/app/`.
- Di chuyển entry point vào `src/main.tsx`.
- Di chuyển stylesheet vào `src/styles/`.
- Di chuyển mock data vào `src/mocks/`.
- Di chuyển UI dùng chung vào `src/shared/components/`.
- Di chuyển thanh toán sang `src/features/billing/`.
- Di chuyển cổng khách hàng sang `src/features/customer-portal/`.
- Chuẩn hóa import alias `@/` trong source chính.
- Vite đọc cấu hình Figma theo cách tùy chọn và dùng cấu hình rỗng khi file không tồn tại.
- Thêm npm scripts `typecheck` và `test`.
- Thêm `.gitignore` và npm lockfile.
- Thêm test runner tự động cho workflow.

## File bảo toàn

Không thay đổi chức năng hoặc giao diện của `App.tsx`, UI primitives, mock data, workflow và các feature; chỉ di chuyển và sửa import.

## Kết quả kiểm tra

- `npm run typecheck`: PASS.
- `npm run build`: PASS.
- `npm test`: PASS, 4/4 test workflow.
- Không chạy lint vì package hiện tại không cấu hình ESLint.
- Không có trình duyệt/Copilot browser trong phiên kiểm tra để chụp ảnh trước/sau.
