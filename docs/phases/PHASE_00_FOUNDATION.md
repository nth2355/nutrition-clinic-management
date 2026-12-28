# Phase 0 - Project Foundation & Frontend Refactoring

## 1. Hiện trạng trước triển khai

Frontend đã ở dạng React + TypeScript + Vite + Tailwind CSS v4 trong workspace `frontend/`. Một lần refactor trước đó đã:

- tách app, layout, feature, mock, service và shared.
- tạo các layout staff/customer.
- tạo npm lockfile, alias `@/`, script typecheck/build/test.
- kết nối một số billing/customer feature.
- bảo toàn phần lớn giao diện Figma.

Trước Phase 0, `App.tsx` vẫn giữ state demo và khối khởi tạo dữ liệu lớn; routing staff chủ yếu phụ thuộc state trong bộ nhớ, chưa có route 404 rõ ràng; một số tài liệu chưa mô tả Phase 0.

## 2. Vấn đề phát hiện

| Mức độ | Vấn đề | Xử lý |
|---|---|---|
| Cao | Demo state lớn nằm trong App và JSX | Tách `createInitialAppData` sang `mocks/app-data.ts` |
| Trung bình | Route staff không phản ánh đầy đủ trong URL | Chuẩn hóa hash `#/staff/...` và đồng bộ refresh |
| Trung bình | Không có route staff không tồn tại | Thêm Not Found cho hash staff không hợp lệ |
| Thấp | Cấu hình API chưa có ví dụ env | Thêm `.env.example` và chuẩn hóa URL |
| Thấp | Tài liệu Phase 0 chưa theo cấu trúc yêu cầu | Thêm tài liệu architecture, phase và progress |

## 3. Kế hoạch thực hiện

1. Xác minh Git status và baseline build/test.
2. Xác nhận những phần UI/architecture đã đạt yêu cầu là VERIFIED.
3. Tách mock state khỏi component orchestration.
4. Chuẩn hóa hash route và 404.
5. Chuẩn hóa API base URL và environment sample.
6. Bổ sung routing unit test.
7. Cập nhật tài liệu và tiến độ.

## 4. Thay đổi đã thực hiện

- Thêm `frontend/src/mocks/app-data.ts` để tạo dữ liệu demo ban đầu.
- Cập nhật `App.tsx` dùng `createInitialAppData` và `AppData`.
- Mở rộng `frontend/src/app/router/routes.ts` với staff route map.
- Đồng bộ view với hash route và refresh; navigation staff cập nhật hash.
- Thêm Not Found cho route staff không hợp lệ.
- Chuẩn hóa trailing slash và leading slash trong API client.
- Thêm `frontend/.env.example`.
- Bổ sung unit test cho route staff.
- Cập nhật README và tài liệu architecture/progress.

## 5. Kết quả kiểm thử

Các lệnh chạy qua `cmd.exe` do PowerShell execution policy chặn script `.ps1`:

- `npm ci`: PASS.
- `npm run typecheck`: PASS.
- `npm run build`: PASS.
- `npm test`: PASS, bao gồm workflow hiện có và route staff.
- Browser smoke test: PASS tại Vite dev server `127.0.0.1:8443`.
  - Trang Tổng quan, Hồ sơ bệnh nhân, Cổng khách hàng và route 404 render đúng.
  - Refresh trực tiếp `#/staff/patients` giữ đúng trang.
  - Responsive kiểm tra 375px: không phát hiện lỗi tràn ngang cấp trang; table vẫn cuộn trong vùng riêng.
  - Không ghi nhận console warning/error trong lượt smoke test.
- Visual regression screenshot: NOT VERIFIED vì chưa có snapshot/baseline browser.
- Lint: NOT VERIFIED vì repository không cấu hình ESLint và không cài dependency mới.

## 6. Những vấn đề còn tồn tại

- `App.tsx` vẫn là component orchestration rất lớn; chưa tách toàn bộ 59 luồng vào feature pages.
- Demo role guard và authentication chỉ chạy client-side.
- Backend, database, persistence, secrets, RBAC máy chủ và AI thực tế chưa tồn tại.
- Không có unit test cho từng feature hoặc trang.
- Không có environment-specific test cho responsive/console/browser.

## 7. Tiêu chí nghiệm thu

- Audit workspace và Git status: PASS.
- Kiến trúc feature-based hợp lý: PASS.
- Giao diện hiện tại được bảo toàn: PASS.
- Không mất chức năng: PASS theo build/test.
- Build production thành công: PASS.
- Mock state được tách khỏi JSX: PASS.
- Routing refresh cơ bản: PASS.
- API readiness: PASS ở mức cấu hình client.
- Tài liệu: PASS.
