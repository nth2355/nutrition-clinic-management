# NurtureCare

Ứng dụng web quản lý phòng khám nhi và tư vấn dinh dưỡng cho trẻ em, tích hợp giao diện AI Agent phục vụ nhân viên nội bộ và Cổng thông tin khách hàng dành cho phụ huynh hoặc người giám hộ.

Đây là ứng dụng ReactJS + TypeScript + Vite + Tailwind CSS v4 với backend FastAPI,
PostgreSQL, server-side session và RBAC. Phase 2 đã nghiệm thu authentication và QT01–QT05.
Phase 3 đã hoàn thành Tasks 1–8: PK01–PK09 và DD01 dùng API thực tế; migration phát triển,
PostgreSQL integration, browser E2E và review tổng thể đã được nghiệm thu.
Dinh dưỡng ngoài DD01, thanh toán, AI Agent và Customer Portal vẫn là demo hoặc PLANNED.
Các phần mô tả quy trình tổng thể bên dưới không đồng nghĩa tất cả chức năng đã phát hành.

## Mục tiêu của hệ thống

- Số hóa hồ sơ bệnh nhân, lịch khám, tiếp nhận, thăm khám và bệnh án.
- Quản lý chỉ số thể chất, đánh giá dinh dưỡng, thực phẩm, thực đơn và lộ trình.
- Kết nối khám bệnh, tư vấn dinh dưỡng, thanh toán và bàn giao thông tin chăm sóc.
- Hỗ trợ nhân viên nội bộ bằng AI Agent trong phạm vi quyền hạn.
- Cung cấp cổng riêng để phụ huynh xem nội dung chăm sóc đã được công bố.
- Theo dõi hoạt động, doanh thu, nhân sự và dữ liệu vận hành trong một nền tảng tập trung.

## Hệ thống gồm hai giao diện

### Back Office

Giao diện dành cho nhân viên phòng khám:

- Quản trị viên.
- Quản lý phòng khám.
- Nhân viên lễ tân.
- Điều dưỡng.
- Bác sĩ.
- Chuyên gia dinh dưỡng.
- Nhân viên thu ngân.

### Customer Portal

Giao diện dành cho phụ huynh hoặc người giám hộ. Khách hàng đăng nhập bằng mã bệnh nhân và mật khẩu do phòng khám cấp; chỉ xem ba nhóm thông tin đã công bố:

- Lộ trình dinh dưỡng.
- Lời nhắc của bác sĩ.
- Lịch sử khám và tư vấn được công bố.

## Sáu phân hệ nghiệp vụ

| Phân hệ | Mã | Chức năng chính |
|---|---|---|
| Quản lý phòng khám | PK01–PK09 | Hồ sơ bệnh nhân, người giám hộ, tiền sử, dị ứng, lịch khám, tiếp nhận, thăm khám, bệnh án, đơn thuốc, tái khám, lời nhắc và công bố lịch sử khám. |
| Quản lý và tư vấn dinh dưỡng | DD01–DD11 | Chỉ số thể chất, BMI, đánh giá dinh dưỡng, thực phẩm, thực đơn, lộ trình, lịch tư vấn, biểu đồ tăng trưởng, theo dõi, đánh giá và công bố kế hoạch. |
| Quản trị và hỗ trợ | QT01–QT09 | Tài khoản, phân quyền, nhân sự, lịch làm việc, dịch vụ, thông báo, báo cáo, nhật ký và sao lưu giả lập trong phiên. |
| AI Agent | AI01–AI12 | Hỏi đáp nội bộ, ngữ cảnh hội thoại, RAG kho tri thức, tra cứu dữ liệu, hỗ trợ đặt lịch, tóm tắt hồ sơ, bản nháp thực đơn và quản lý lịch sử tương tác. |
| Quản lý thanh toán | TT01–TT12 | Bảng giá, phương thức thanh toán, hóa đơn, ghi nhận và xác nhận giao dịch, trạng thái hóa đơn, in phiếu, báo cáo doanh thu, tài khoản khách hàng và phiếu QR truy cập. |
| Cổng thông tin khách hàng | KH01–KH06 | Đăng nhập, xem lộ trình công bố, xem lời nhắc, xem lịch sử khám, đổi mật khẩu và đăng xuất. |

Chi tiết yêu cầu và trạng thái hiện tại được ghi trong [docs/MODULE_MAPPING.md](docs/MODULE_MAPPING.md).

## Vai trò người dùng

| Vai trò | Trách nhiệm chính |
|---|---|
| Quản trị viên | Tài khoản nhân viên, phân quyền, cấu hình, kho tri thức và giám sát hệ thống. |
| Quản lý phòng khám | Nhân sự, dịch vụ, giá, doanh thu, báo cáo và giám sát hoạt động. |
| Nhân viên lễ tân | Hồ sơ bệnh nhân, lịch hẹn, tiếp nhận, hàng đợi và hỗ trợ cấp tài khoản có điều kiện. |
| Điều dưỡng | Ghi nhận chiều cao, cân nặng và các chỉ số thể chất. |
| Bác sĩ | Thăm khám, kết quả khám, chỉ định, lời nhắc, tái khám và công bố lịch sử đã phép hiển thị. |
| Chuyên gia dinh dưỡng | Đánh giá, thực đơn, lộ trình, theo dõi kết quả, phê duyệt và công bố kế hoạch. |
| Nhân viên thu ngân | Lập hóa đơn, ghi nhận thanh toán, đối chiếu số tiền thực nhận và xác nhận thanh toán. |
| Khách hàng | Xem nội dung chăm sóc đã công bố của hồ sơ được liên kết. |

Một nhân viên có thể đảm nhiệm nhiều vai trò. Quyền hiển thị trong frontend chỉ là mô phỏng; quyền truy cập thực tế phải được kiểm tra và bảo vệ tại backend.

## Quy trình nghiệp vụ chính

1. Lễ tân xác minh người giám hộ, tạo hoặc tra cứu hồ sơ trẻ.
2. Lễ tân đăng ký khám bệnh, tư vấn dinh dưỡng hoặc cả hai; tạo lịch hẹn hoặc lượt đến trực tiếp.
3. Điều dưỡng ghi nhận chỉ số thể chất.
4. Bác sĩ thăm khám nếu có dịch vụ khám bệnh.
5. Chuyên gia dinh dưỡng đánh giá nếu có dịch vụ tư vấn.
6. Bác sĩ hoặc chuyên gia lập thông tin chăm sóc phù hợp.
7. Thu ngân lập hóa đơn theo dịch vụ và giá áp dụng.
8. Thu ngân ghi nhận và xác nhận khoản thanh toán thực nhận.
9. Sau khi thanh toán thành công, nhân viên được phân quyền có thể cấp tài khoản khách hàng lần đầu.
10. Phụ huynh đăng nhập bằng ID bệnh nhân, đổi mật khẩu tạm thời và xem nội dung đã công bố.
11. Các lượt tái khám hoặc tái đánh giá tiếp tục cập nhật dữ liệu chăm sóc, bệnh án và kế hoạch.

## Quy tắc nghiệp vụ

- Chỉ cấp tài khoản khách hàng lần đầu sau thanh toán được xác nhận và xác minh người giám hộ.
- Tên đăng nhập là ID bệnh nhân; mỗi hồ sơ chỉ có một tài khoản demo.
- Mật khẩu tạm thời chỉ được sinh và hiển thị lúc cấp hoặc đặt lại.
- Bắt buộc đổi mật khẩu trong lần đăng nhập đầu tiên.
- QR truy cập chỉ dẫn tới trang đăng nhập; không chứa mật khẩu, token hoặc dữ liệu bệnh án.
- Tái khám sử dụng tài khoản hiện có, không tạo lại tài khoản hoặc tự động đặt lại mật khẩu.
- Chỉ thu ngân được phân quyền xác nhận đã nhận tiền.
- Quét QR thanh toán không đồng nghĩa thanh toán thành công.
- Chỉ bác sĩ hoặc chuyên gia có thẩm quyền công bố nội dung chuyên môn.
- AI chỉ hỗ trợ nhân viên nội bộ; khách hàng không trò chuyện trực tiếp với AI.

## AI Agent

AI Agent được thiết kế để hỗ trợ hỏi đáp chuyên môn, duy trì ngữ cảnh, truy xuất tài liệu RAG, tra cứu hồ sơ theo quyền hạn, hỗ trợ đặt lịch, tóm tắt hồ sơ, tạo bản nháp thực đơn và nhắc việc nội bộ.

AI Agent không được:

- Tự chẩn đoán bệnh.
- Tự kê đơn hoặc thay đổi quyết định chuyên môn.
- Tự công bố kế hoạch dinh dưỡng, lời nhắc hoặc lịch sử khám.
- Xác nhận thanh toán.
- Cấp tài khoản khách hàng.
- Sinh hoặc truy xuất mật khẩu thật.
- Truy cập cơ sở dữ liệu ngoài API được cấp quyền.

Bản frontend mô phỏng hiện tại chỉ minh họa hội thoại, ngữ cảnh và xác nhận tác vụ. Không có LLM, RAG, Tool Calling hoặc Task Scheduler thực tế.

## Cài đặt và chạy

Yêu cầu Node.js và npm.

```sh
cd frontend
npm install
npm run dev
```

Copy `frontend/.env.example` thành `frontend/.env.local` nếu cần cấu hình API backend ở phase sau. Hiện tại frontend không cần biến môi trường để chạy demo:

```sh
# frontend/.env.local
VITE_API_BASE_URL=
```

Ứng dụng chạy mặc định trên `http://localhost:8443`.

## Phase 2 — Authentication và quản trị

Frontend sử dụng backend authentication thật. Backend chạy tại `http://127.0.0.1:8100`
và frontend gửi cookie credentials cùng CSRF token cho write request.

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m scripts.bootstrap_admin
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8100
```

Bootstrap không nhận mật khẩu qua command line hoặc biến môi trường. Nó kiểm tra
đăng nhập và mật khẩu bằng prompt ẩn; không ghi hoặc reset mật khẩu admin hiện có.

```powershell
cd frontend
npm.cmd run dev
```

Đăng nhập bằng tài khoản quản trị đã bootstrap. Tài khoản tạm bắt buộc đổi mật khẩu.
Không dùng tài khoản demo/capability demo để vượt qua backend.

## Kiểm tra

```sh
cd frontend
npm run typecheck
npm run build
npm test
npm run format
```

## Backend và PostgreSQL

Môi trường Phase 1.1: Python 3.12 và PostgreSQL 18. Chạy từ PowerShell;
dùng `npm.cmd` nếu execution policy chặn `npm.ps1`.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
if (!(Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

Nếu không có `py`, dùng đường dẫn tuyệt đối đến Python 3.12. Không cần activate venv.
Trên máy kiểm tra, Python có tại
`C:\Users\nth23\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`.

Kiểm tra server bằng `Get-Service *postgres*`, `psql --version` và
`pg_isready -h 127.0.0.1 -p 5432`. Phiên bản client không xác nhận phiên bản server.
Đăng nhập quản trị cục bộ bằng `psql -h 127.0.0.1 -p 5432 -U postgres -d postgres -W`.
Nhập mật khẩu vào prompt ẩn; không gửi vào hội thoại hoặc đặt trên command line.
Trong psql, kiểm tra trước khi tạo:

```sql
SELECT version();
SELECT datname, pg_get_userbyid(datdba) AS owner
FROM pg_database WHERE datname IN ('nurturecare', 'nurturecare_test');
SELECT rolname, rolsuper, rolcreatedb, rolcreaterole
FROM pg_roles WHERE rolname IN ('nurturecare_app', 'nurturecare_test_app');
```

Chỉ chạy các lệnh tạo tương ứng nếu role/database chưa tồn tại. Nếu đã tồn tại,
dùng lại sau khi kiểm tra owner và quyền; không xóa, reset mật khẩu hoặc đổi owner tùy tiện.

```sql
CREATE ROLE nurturecare_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
\password nurturecare_app
CREATE DATABASE nurturecare OWNER nurturecare_app;
CREATE ROLE nurturecare_test_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
\password nurturecare_test_app
CREATE DATABASE nurturecare_test OWNER nurturecare_test_app;
```

Hai database dùng hai role riêng. Với database mới, kết nối từng database bằng admin
và chạy `REVOKE CREATE ON SCHEMA public FROM PUBLIC;`.
Backend phát triển dùng role owner không phải superuser để chạy DDL; tách migration role
và runtime DML role khi triển khai production. Không sửa `pg_hba.conf` để bỏ xác thực.

Điền `DATABASE_URL` trong `backend/.env` theo `.env.example`, thay `CHANGE_ME` cục bộ.
Percent-encode ký tự đặc biệt trong username/password của URL; không in URL để kiểm tra.
Giữ `APP_ENV=development`. `.env` đã bị Git ignore; kiểm tra bằng
`git check-ignore .env` từ thư mục backend. Không commit file hoặc dùng `Get-Content .env` trong log.

Kiểm tra client bằng `psql -h 127.0.0.1 -p 5432 -U nurturecare_app -d nurturecare -W`
rồi `SELECT current_database(), current_user, version();`.
Nếu database hiện hữu có bảng nhưng chưa có Alembic revision, dừng để đối chiếu schema;
không tự `stamp`, reset hoặc áp migration lên dữ liệu chưa được kiểm tra.

```powershell
# Từ backend, sau khi cấu hình xong
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic heads
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m alembic current
.\.venv\Scripts\python.exe -m alembic check
.\.venv\Scripts\python.exe -m scripts.seed_dev
.\.venv\Scripts\python.exe -m scripts.seed_dev
.\.venv\Scripts\python.exe -m pytest tests/test_health.py
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8100
```

Integration tests: điền `TEST_DATABASE_URL` dùng role `nurturecare_test_app` và database
`nurturecare_test` riêng, cùng `ALLOW_DATABASE_TEST_RESET=nurturecare_test` trong `.env`.
Chạy `.\.venv\Scripts\python.exe -m pytest tests/test_database.py -rs`.
Thiếu URL sẽ SKIP, không phải PASS. Bộ test yêu cầu database **trống**, local host,
role owner không có quyền superuser/createdb/createrole và không sở hữu database phát triển.
Nó thực hiện upgrade → downgrade → upgrade và dọn schema đã tạo sau kiểm thử;
không chạy downgrade thủ công trên database phát triển. Nếu test bị ngắt và để lại bảng,
kiểm tra thủ công đúng database test trước khi dọn; không xóa database.

Xem [báo cáo Phase 1.1](docs/phases/PHASE_01_1_DATABASE_VERIFICATION.md) để xem bằng chứng nghiệm thu PostgreSQL thực tế.

- Liveness: `GET http://127.0.0.1:8100/api/v1/health`
- Readiness: `GET http://127.0.0.1:8100/api/v1/health/ready`
- Swagger: `http://127.0.0.1:8100/docs`

## Cấu trúc nguồn

```text
frontend/
├── public/
├── src/
│   ├── app/
│   │   ├── providers/
│   │   └── router/
│   ├── assets/
│   ├── config/
│   ├── features/
│   │   ├── billing/
│   │   ├── customer-portal/
│   │   └── các README ranh giới cho feature chưa triển khai
│   ├── layouts/
│   ├── mocks/
│   ├── services/
│   ├── shared/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── lib/
│   │   ├── types/
│   │   └── utils/
│   └── styles/
└── tests/
```

- `frontend/src/app/App.tsx`: điều phối ứng dụng nhân viên và dữ liệu phiên demo.
- `frontend/src/layouts/`: layout auth, staff và customer.
- `frontend/src/features/`: ranh giới nghiệp vụ billing và customer portal.
- `frontend/src/mocks/demo.ts`: dữ liệu minh họa.
- `frontend/src/services/workflow.ts`: quy tắc thanh toán, tài khoản và công bố demo.
- `frontend/src/shared/components/ui/`: component giao diện dùng chung.
- `frontend/src/styles/index.css`: stylesheet toàn cục và theme.

## Sử dụng và phạm vi demo

Authentication, administration và clinic yêu cầu tài khoản thật đã bootstrap và quyền backend tương ứng. Customer Portal chưa phát hành tài khoản thật; không có demo login vượt qua backend.
Các màn hình dinh dưỡng, thanh toán, AI và Customer Portal ngoài phạm vi hiện tại chỉ mô tả luồng tương lai hoặc dùng dữ liệu minh họa. Chúng không phải chức năng đã nghiệm thu.
Lỗi API authentication/administration/clinic được hiển thị để xử lý, không thay bằng dữ liệu demo.

## Trạng thái triển khai

Biểu tượng trạng thái:

- `Implemented`: đã có chức năng thật; Verified chỉ dùng khi đã thực thi kiểm thử.
- `Partial`: chỉ có một phần luồng hoặc chưa liên kết với backend.
- `Mock/Demo`: đang mô phỏng bằng dữ liệu trong phiên.
- `Not Implemented`: chưa triển khai.

Authentication, administration và clinic đã kết nối backend với dữ liệu lưu tại PostgreSQL. Các khu vực chưa triển khai tiếp tục được đánh dấu demo. Phase 3 đã được nghiệm thu; xem báo cáo để biết bằng chứng và giới hạn.

## Tài liệu dự án

- [Kiến trúc](docs/ARCHITECTURE.md)
- [Kiến trúc frontend Phase 0](docs/architecture/FRONTEND_ARCHITECTURE.md)
- [Báo cáo Foundation Phase 0](docs/phases/PHASE_00_FOUNDATION.md)
- [Báo cáo Phase 1](docs/phases/PHASE_01_ARCHITECTURE_DATABASE.md)
- [Tiến độ dự án](docs/PROJECT_PROGRESS.md)
- [Báo cáo refactor](docs/REFACTOR_REPORT.md)
- [Ánh xạ module](docs/MODULE_MAPPING.md)
- [Hướng dẫn phát triển](docs/DEVELOPMENT_GUIDE.md)

## Giới hạn và hướng phát triển

Ngoài phạm vi Phase 3 hiện tại:

- Nghiệp vụ dinh dưỡng ngoài số đo DD01; không tự động chẩn đoán hoặc kê đơn.
- Vòng đời tài khoản khách hàng, QR, Customer Portal và gửi thông báo bên ngoài.
- Thanh toán, đối soát, LLM/RAG và AI Agent thực tế.
- Nghiệm thu triển khai production, tải lớn, sao lưu/khôi phục và đa chi nhánh.

## Kiểm thử clinic — Phase 3

Trong backend, dùng môi trường Python đã cài test/browser extras và Chrome cục bộ.
TEST_DATABASE_URL phải trỏ đến database kiểm thử riêng và thỏa safety guards hiện có;
không dùng database phát triển cho lệnh pytest.

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider --tb=short
# Chỉ kiểm thử giao diện qua API và PostgreSQL thật:
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider --tb=short tests/test_clinic_browser.py
```

Trong frontend:

```powershell
npm.cmd test
npm.cmd run typecheck
npm.cmd run build -- --outDir .test-build/phase3-20270102
```

Browser tests tự mở cổng loopback tạm và dừng tiến trình do test tạo; không yêu cầu
backend/frontend phát triển đang chạy. Chúng dùng dữ liệu tổng hợp, không lưu mật khẩu
hoặc browser storage vào artifact. Bộ kiểm thử cuối: 124 passed trong backend (gồm 4
browser tests), 17 frontend tests passed. Typecheck/build đạt.
Xem [báo cáo Phase 3](docs/phases/PHASE_03_CLINIC_MANAGEMENT.md) để biết phạm vi đã kiểm chứng.
Cần cấu hình VITE_API_BASE_URL phù hợp khi build để sử dụng thực tế; artifact kiểm thử
không phải một lần triển khai production.

### Nghiệm thu trình duyệt trên development

Chạy từ backend sau khi cấu hình môi trường local và áp dụng Alembic upgrade head:

```powershell
$env:RUN_DEVELOPMENT_BROWSER_TESTS='1'
.\.venv\Scripts\python.exe -m scripts.verify_phase3_browser
.\.venv\Scripts\python.exe -m scripts.verify_phase2_browser
Remove-Item Env:RUN_DEVELOPMENT_BROWSER_TESTS
```

Script kiểm tra đúng database local, tạo dữ liệu tổng hợp, rồi vô hiệu hóa tài khoản/phân công do nó tạo và thu hồi phiên; giữ lịch sử lâm sàng/audit. Đây là thao tác ghi dữ liệu nghiệm thu có chủ đích, không reset database. Kết quả Phase 3: 3 workflow đạt; regression Phase 2: 15 kiểm tra đạt.
Bằng chứng migration/seed hai lần: [PHASE03_DATABASE_VERIFICATION.json](docs/database/PHASE03_DATABASE_VERIFICATION.json).
