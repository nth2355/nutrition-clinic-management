# NurtureCare — bản trình diễn V2

Phần mềm mô phỏng quản lý phòng khám nhi và tư vấn dinh dưỡng bằng React, TypeScript, Vite và Tailwind CSS v4.

## Cài đặt và chạy

```sh
cd frontend
npm install
npm run dev
npm run typecheck
npm run build
npm test
```

Ứng dụng mặc định chạy trên `http://localhost:8443`. Cổng khách hàng dùng hash route `#/customer/login`.

## Cấu trúc nguồn

- `frontend/src/app/App.tsx`: ứng dụng nhân viên và điều phối dữ liệu phiên.
- `frontend/src/main.tsx`: entry point React.
- `frontend/src/features/billing/`: chi tiết thanh toán và cấp tài khoản khách hàng.
- `frontend/src/features/customer-portal/`: cổng đăng nhập, đổi mật khẩu và thông tin đã công bố.
- `frontend/src/mocks/demo.ts`: dữ liệu minh họa.
- `frontend/src/services/workflow.ts`: quy tắc thanh toán, cấp tài khoản và công bố demo.
- `frontend/src/shared/components/ui.tsx`: component và primitive giao diện dùng chung.
- `frontend/src/styles/index.css`: CSS toàn cục và theme Tailwind.

Xem `docs/ARCHITECTURE.md`, `docs/REFACTOR_REPORT.md`, `docs/MODULE_MAPPING.md` và `docs/DEVELOPMENT_GUIDE.md`.

## Trình diễn

Chọn một trong tám vai trò bằng **Chế độ trình diễn**: quản trị viên, quản lý, lễ tân, điều dưỡng, bác sĩ, chuyên gia dinh dưỡng, thu ngân và khách hàng. Vai trò khách hàng mở cổng đăng nhập riêng, không tự đăng nhập và không cung cấp chức năng nhân viên.

- **Tài khoản mẫu:** `BN0001` / `MinhHoa2026!`. Đây là mật khẩu minh họa đã công bố trong tài liệu, không phải thông tin riêng tư. Sau khi đăng nhập lần đầu, đặt mật khẩu mới để xem ba nhóm thông tin đã công bố.
- **Cấp tài khoản:** trong vai lễ tân hoặc thu ngân, mở **Tài khoản khách hàng**. `BN0006` có thanh toán xác nhận và người giám hộ đã xác minh; `BN0012` còn hóa đơn chưa thanh toán; `BN0013` có chuyển khoản đã ghi nhận nhưng chưa được đối chiếu (đánh dấu xác minh người giám hộ để thử riêng điều kiện thanh toán). Mật khẩu cấp mới chỉ xuất hiện trong phiếu vừa tạo.
- **Thanh toán:** thu ngân mở hóa đơn, ghi nhận tiền mặt hoặc chuyển khoản, rồi đối chiếu tiền thực nhận ở bước riêng. Chưa đủ tiền thì không thể xác nhận hoặc cấp tài khoản lần đầu.
- **Công bố:** bác sĩ mở **Khám bệnh → Công bố lịch sử** hoặc **Lời nhắc**. Chuyên gia mở **Dinh dưỡng → Lộ trình**, lưu nháp, gửi duyệt, phê duyệt rồi xem trước và công bố. Bản sửa chưa công bố không thay thế phiên bản khách hàng đã thấy.
- **AI nội bộ:** lễ tân gửi “Đặt lịch tái khám dinh dưỡng cho BN0001 vào tuần tới”, chọn giờ rồi xác nhận. Có thể tắt AI ở **Cài đặt → Hệ thống** để thử đường làm thủ công.
- **Đặt lại dữ liệu:** tải lại toàn bộ ứng dụng để khởi tạo phiên mới. Dữ liệu và hàm băm mật khẩu không lưu vào bộ nhớ bền của trình duyệt.

## Phạm vi chức năng

✓ Có luồng cơ bản; ◐ Triển khai một phần; — Chưa triển khai; ○ Tùy chọn.

| Nhóm      | Mức bao phủ                                                                                                                                                                                                                                                                                                                                                      |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| PK01–PK09 | PK01 ◐ hồ sơ và người giám hộ; PK02 ✓ lịch và trạng thái; PK03 ◐ hàng đợi và lượt đến trực tiếp; PK04 ◐ thăm khám; PK05 ◐ bệnh án; PK06 ◐ đơn thuốc dạng ghi chú; PK07 ◐ tái khám; PK08 ✓ lời nhắc; PK09 ✓ công bố bản tóm tắt riêng                                                                                                                             |
| DD01–DD11 | DD01 ◐ đo và BMI; DD02 ◐ đánh giá; DD03 ◐ danh mục thực phẩm; DD04 ◐ mẫu; DD05 ◐ trình soạn lộ trình; DD06 ◐ lịch tư vấn; DD07 ◐ biểu đồ tăng trưởng; DD08 ◐ ghi nhận nội bộ; DD09 ◐ đánh giá hiệu quả; DD10 ◐ sửa bản nháp và xem lịch sử công bố; DD11 ✓ duyệt và công bố tách biệt                                                                            |
| QT01–QT09 | QT01 ◐ tài khoản; QT02 ◐ ma trận theo vai trò; QT03 ◐ nhân sự; QT04 ◐ ca trực; QT05 ◐ danh mục; QT06 ◐ thông báo; QT07 ◐ báo cáo; QT08 ◐ nhật ký; QT09 ◐ sao lưu giả lập trong phiên                                                                                                                                                                             |
| AI01–AI12 | AI01 ◐ hỏi đáp theo tình huống; AI02 ✓ ngữ cảnh và hội thoại; AI03 ◐ tóm tắt; AI04 ◐ tạo lịch có xác nhận (chưa có đổi/hủy qua AI); AI05 ◐ tổng hợp; AI06 — chưa có tạo nháp lời nhắc bằng AI; AI07 — chưa có cảnh báo theo ngưỡng đã cấu hình; AI08 ◐ tóm tắt hồ sơ; AI09 ◐ bản nháp thực đơn; AI10 ◐ tra cứu; AI11 ◐ danh mục nguồn; AI12 ◐ lịch sử và nhật ký |
| TT01–TT12 | TT01 ◐ bảng giá, giá trên hóa đơn được giữ nguyên; TT02 ◐ cấu hình phương thức; TT03 ◐ lập hóa đơn; TT04 ✓ ghi nhận; TT05 ✓ đối chiếu và xác nhận; TT06 ◐ trạng thái và nhật ký; TT07 ✓ in; TT08 ◐ giao dịch; TT09 ✓ cấp có điều kiện; TT10 ◐ phiếu in và liên kết nội bộ, chưa có mã QR quét được; TT11 ◐ báo cáo doanh thu; TT12 ○ không triển khai            |
| KH01–KH06 | KH01 ✓ đăng nhập và chặn lần đầu; KH02 ✓ lộ trình công bố; KH03 ✓ lời nhắc công bố; KH04 ✓ lịch sử công bố; KH05 ✓ đổi mật khẩu; KH06 ✓ đăng xuất                                                                                                                                                                                                                |
| BR01–BR10 | BR01 ✓ thanh toán đã xác nhận; BR02 ✓ tài khoản duy nhất; BR03 ✓ tái sử dụng; BR04 ✓ vai trò và xác minh; BR05 ◐ chưa có mã QR triển khai; BR06 ✓ mật khẩu tạm; BR07 ✓ lọc theo hồ sơ và phiên; BR08 ✓ kiểm tra vai trò công bố; BR09 ✓ chỉ thu ngân xác nhận; BR10 ✓ yêu cầu xác minh khi đặt lại hoặc thu hồi                                                  |

## Kiểm thử và giới hạn

```sh
tmp="$(mktemp -d)"
pnpm exec tsc src/services/workflow.ts src/demo.ts --module commonjs --target es2022 --outDir "$tmp" --skipLibCheck
NC_TEST_BUILD="$tmp" node --test tests/workflow.cjs
```

Ứng dụng không gọi API, không dùng dữ liệu y tế thật và không khởi tạo giao dịch. Quyền nhân viên và tài khoản chỉ là mô phỏng. Hạ tầng thật phải xác thực và phân quyền phía máy chủ, dùng hàm băm mật khẩu chuyên dụng với salt, HTTPS, giới hạn thử mật khẩu, phiên an toàn, kho hồ sơ được bảo vệ, nhật ký bảo mật và giao dịch nguyên tử. Phiếu truy cập hiện ghi rõ không thể quét; bản triển khai thực chỉ được mã hóa URL đăng nhập HTTPS, không kèm mã bệnh nhân, mật khẩu, token hoặc thông tin y tế. Kiểm thử tự động hiện tập trung vào quy tắc dịch vụ; không thay thế kiểm thử trình duyệt và kiểm thử bảo mật.
