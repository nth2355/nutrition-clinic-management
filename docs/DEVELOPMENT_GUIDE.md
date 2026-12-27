# Hướng dẫn phát triển

## Cài đặt

```sh
cd frontend
npm install
npm run dev
```

## Kiểm tra

```sh
npm run typecheck
npm run build
npm test
npm run format
```

## Quy tắc file

- Component React đặt trong PascalCase.
- Function và biến đặt camelCase.
- Feature dùng `frontend/src/features/<feature>/`.
- Component UI được nhiều feature dùng đặt ở `frontend/src/shared/components/`.
- Dữ liệu demo đặt ở `frontend/src/mocks/`.
- Quy tắc gọi API hoặc dữ liệu tương lai đặt ở `frontend/src/services/`.
- Dùng alias `@/` cho import từ `src`.

## Thêm feature

1. Tạo thư mục nhỏ dưới `frontend/src/features/<ten-feature>/`.
2. Chỉ tạo component/page/service/type thực sự cần.
3. Tách state phức tạp ra hook hoặc service.
4. Cập nhật điều hướng trong `frontend/src/app/App.tsx`.
5. Cập nhật tài liệu mapping.

## Thay mock bằng API

Giữ interface của feature service, thay implementation của data source. Không để component gọi fetch trực tiếp. Thêm API client tại `frontend/src/services/api/` khi backend được xác định công nghệ và contract.
