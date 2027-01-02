"""Browser against real HTTP API and guarded PostgreSQL test database."""
import os, socket, subprocess, threading, time, shutil
from pathlib import Path
from contextlib import contextmanager
import uvicorn
from fastapi.middleware.cors import CORSMiddleware
from playwright.sync_api import sync_playwright, expect
from app.main import app
from app.core.config import get_settings
from datetime import timedelta
from app.modules.clinic.schemas import clinic_today
BOOKING_DAY=(clinic_today()+timedelta(days=7)).isoformat()

def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        return s.getsockname()[1]

@contextmanager
def servers(monkeypatch):
    root=Path(__file__).resolve().parents[2]
    api_port,ui_port=free_port(),free_port()
    api,ui=f"http://127.0.0.1:{api_port}",f"http://127.0.0.1:{ui_port}"
    settings=get_settings()
    monkeypatch.setattr(settings,"cors_origins",settings.cors_origins+","+ui)
    monkeypatch.setattr(settings,"public_api_origin",api)
    server=uvicorn.Server(uvicorn.Config(CORSMiddleware(app,allow_origins=[ui],allow_credentials=True,
        allow_methods=["*"],allow_headers=["*"]),host="127.0.0.1",port=api_port,log_level="critical",access_log=False))
    thread=threading.Thread(target=server.run,daemon=True);thread.start()
    env=os.environ.copy();env["VITE_API_BASE_URL"]=api+"/api/v1"
    process=subprocess.Popen([shutil.which("node"),str(root/"frontend/node_modules/vite/bin/vite.js"),
        "--host","127.0.0.1","--port",str(ui_port),"--strictPort"],cwd=root/"frontend",env=env,
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    try:
        from urllib.request import urlopen
        for _ in range(150):
            try:
                with urlopen(ui,timeout=1): pass
                if server.started: break
            except OSError: pass
            time.sleep(.1)
        else: raise AssertionError("Verification servers failed to start")
        yield ui,root
    finally:
        process.terminate();process.wait(timeout=15)
        server.should_exit=True;thread.join(timeout=15)

def login(page,ui,clinic,role):
    page.goto("about:blank")
    page.goto(ui+"/#/staff/patients")
    page.get_by_label("Tên đăng nhập",exact=True).fill(clinic.accounts[role]["name"])
    page.get_by_label("Mật khẩu",exact=True).fill(clinic.accounts[role]["password"])
    page.get_by_role("button",name="Đăng nhập",exact=True).click()
    expect(page.get_by_role("heading",name="Bệnh nhân",exact=True)).to_be_visible()

def save(page,title,button="Lưu"):
    form=page.get_by_role("dialog",name=title,exact=True)
    form.get_by_role("button",name=button,exact=True).click()
    expect(form).not_to_be_visible()
    
def walkin_record_publication(clinic,monkeypatch):
    clinic.shift(day=__import__("datetime").date.fromisoformat(BOOKING_DAY))
    with servers(monkeypatch) as (ui,root),sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True)
        context=browser.new_context(viewport={"width":1366,"height":900})
        page=context.new_page()
        try:
            login(page,ui,clinic,"receptionist")
            page.get_by_role("button",name="Thêm bệnh nhân",exact=True).click()
            form=page.get_by_role("dialog",name="Tạo hồ sơ bệnh nhân",exact=True)
            form.get_by_label("Họ tên trẻ").fill(clinic.names["walkin"])
            form.get_by_label("Ngày sinh",exact=True).fill("2020-01-01")
            form.get_by_label("Giới tính",exact=True).select_option("other")
            save(page,"Tạo hồ sơ bệnh nhân")
            page.get_by_label("Tìm kiếm",exact=True).fill(clinic.names["walkin"])
            page.get_by_role("row").filter(has_text=clinic.names["walkin"]).get_by_role("button",name="Hồ sơ",exact=True).click()
            profile=page.get_by_role("dialog",name="Hồ sơ · "+clinic.names["walkin"],exact=True)
            profile.get_by_role("button",name="Thêm người giám hộ",exact=True).click()
            form=page.get_by_role("dialog",name="Thêm người giám hộ",exact=True)
            form.get_by_label("Họ tên người giám hộ").fill(clinic.names["guardian"])
            form.get_by_label("Quan hệ",exact=True).select_option("parent")
            form.get_by_label("Đã xác minh danh tính và quan hệ").check()
            save(page,"Thêm người giám hộ")
            profile.get_by_role("button",name="Đóng",exact=True).click()
            page.goto(ui+"/#/staff/reception")
            page.get_by_role("button",name="Tiếp nhận trực tiếp",exact=True).click()
            form=page.get_by_role("dialog",name="Tiếp nhận khách đến trực tiếp",exact=True)
            form.get_by_label("Tìm bệnh nhân",exact=True).fill(clinic.names["walkin"])
            option=form.locator('select[name="patient_id"] option').filter(has_text=clinic.names["walkin"])
            expect(option).to_have_count(1)
            form.locator('select[name="patient_id"]').select_option(option.get_attribute("value"))
            form.get_by_label("Bác sĩ phụ trách").select_option(str(clinic.accounts["doctor"]["staff_id"]))
            form.locator('input[name="service_ids"]').first.check()
            expect(form.locator('select[name="guardian_id"] option')).to_have_count(2)
            form.locator('select[name="guardian_id"]').select_option(index=1)
            form.get_by_label("Điều dưỡng",exact=True).select_option(str(clinic.accounts["nurse"]["staff_id"]))
            form.get_by_label("Đã đối chiếu danh tính").check()
            save(page,"Tiếp nhận khách đến trực tiếp")
            expect(page.get_by_text(clinic.names["walkin"],exact=True)).to_be_visible()
            context.clear_cookies()
            login(page,ui,clinic,"doctor")
            page.goto(ui+"/#/staff/examinations")
            page.get_by_role("button",name="Mở lượt khám",exact=True).click()
            record=page.get_by_role("dialog",name="Hồ sơ khám bệnh",exact=True)
            record.get_by_role("button",name="Bắt đầu khám",exact=True).click()
            save(page,"Bắt đầu khám")
            record.get_by_role("button",name="Ghi kết quả khám",exact=True).click()
            form=page.get_by_role("dialog",name="Ghi kết quả khám",exact=True)
            for label in ("Triệu chứng","Kết quả khám","Chẩn đoán do bác sĩ nhập","Hướng dẫn điều trị"):
                form.get_by_label(label,exact=True).fill("Synthetic clinician input")
            save(page,"Ghi kết quả khám")
            record.get_by_role("button",name="Tạo đơn thuốc",exact=True).click()
            form=page.get_by_role("dialog",name="Tạo đơn thuốc",exact=True)
            for label in ("Tên thuốc","Liều dùng","Tần suất","Thời gian","Hướng dẫn"):
                form.get_by_label(label,exact=True).fill("Synthetic clinician input")
            save(page,"Tạo đơn thuốc")
            record.get_by_role("button",name="Soạn lời nhắc",exact=True).click()
            form=page.get_by_role("dialog",name="Soạn lời nhắc",exact=True)
            form.get_by_label("Tiêu đề",exact=True).fill("Synthetic reminder")
            form.get_by_label("Nội dung lời nhắc",exact=True).fill("Synthetic reminder content")
            save(page,"Soạn lời nhắc")
            record.get_by_role("button",name="Chốt hồ sơ",exact=True).click()
            save(page,"Chốt hồ sơ và đơn thuốc")
            record.get_by_role("button",name="Hoàn tất lượt khám",exact=True).click()
            save(page,"Hoàn tất lượt khám")
            record.get_by_role("button",name="Công bố lời nhắc",exact=True).click()
            save(page,"Công bố lời nhắc")
            record.get_by_role("button",name="Hẹn tái khám",exact=True).click()
            form=page.get_by_role("dialog",name="Hẹn tái khám",exact=True)
            form.get_by_label("Bác sĩ",exact=True).select_option(str(clinic.accounts["doctor"]["staff_id"]))
            form.get_by_label("Dịch vụ",exact=True).select_option(clinic.service_id)
            form.get_by_label("Ngày hẹn",exact=True).fill(BOOKING_DAY)
            form.get_by_role("button",name="09:00–09:30",exact=True).click()
            form.get_by_label("Lý do hẹn",exact=True).fill("Synthetic follow-up")
            form.get_by_label("Hướng dẫn tái khám",exact=True).fill("Synthetic follow-up care")
            save(page,"Hẹn tái khám")
            record.get_by_role("button",name="Tạo bản đính chính",exact=True).click()
            form=page.get_by_role("dialog",name="Đính chính hồ sơ đã chốt",exact=True)
            form.get_by_label("Lý do đính chính",exact=True).fill("Synthetic correction")
            form.get_by_label("Chẩn đoán đính chính",exact=True).fill("Synthetic corrected diagnosis")
            save(page,"Đính chính hồ sơ đã chốt")
            record.get_by_role("button",name="Tạo phiên bản công bố",exact=True).click()
            form=page.get_by_role("dialog",name="Rà soát và công bố hồ sơ",exact=True)
            expect(form.get_by_text("Synthetic corrected diagnosis",exact=True)).to_be_visible()
            form.locator('input[name="prescription_ids"]').check()
            form.locator('input[name="reminder_ids"]').check()
            form.get_by_label("Lý do công bố / cập nhật").fill("Synthetic acceptance")
            form.get_by_label("Tôi đã rà soát").check()
            save(page,"Rà soát và công bố hồ sơ","Xác nhận công bố")
            expect(record.get_by_text("Bản công bố 1",exact=False)).to_be_visible()
            record.get_by_role("button",name="Đóng",exact=True).click()
            page.reload()
            page.get_by_role("tab",name="Hồ sơ khám",exact=True).click()
            expect(page.get_by_role("button",name="Mở hồ sơ",exact=True)).to_be_visible()
            expect(page.get_by_text("DỮ LIỆU MÁY CHỦ",exact=True)).to_be_visible()
            artifact=root/"frontend/.test-build/clinic-task7"
            artifact.mkdir(parents=True,exist_ok=True)
            page.screenshot(path=str(artifact/"desktop.png"),full_page=True)
            page.set_viewport_size({"width":390,"height":844})
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            artifact=root/"frontend/.test-build/clinic-task7"
            artifact.mkdir(parents=True,exist_ok=True)
            page.screenshot(path=str(artifact/"mobile.png"),full_page=True)
        finally:
            context.close();browser.close()

def scheduled_reception_measurement_and_denials(clinic,monkeypatch):
    from scripts.clinic_browser_flows import ensure_guardian
    patient=clinic.patient(clinic.names["scheduled"])
    ensure_guardian(clinic,patient)
    clinic.shift(day=__import__("datetime").date.fromisoformat(BOOKING_DAY))
    with servers(monkeypatch) as (ui,root),sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True)
        context=browser.new_context(viewport={"width":1366,"height":900})
        page=context.new_page()
        try:
            login(page,ui,clinic,"receptionist")
            page.goto(ui+"/#/staff/appointments")
            page.get_by_role("button",name="Tạo lịch hẹn",exact=True).click()
            form=page.get_by_role("dialog",name="Tạo lịch hẹn",exact=True)
            form.get_by_label("Tìm bệnh nhân",exact=True).fill(clinic.names["scheduled"])
            form.get_by_label("Bệnh nhân",exact=True).select_option(patient["id"])
            form.get_by_label("Bác sĩ",exact=True).select_option(str(clinic.accounts["doctor"]["staff_id"]))
            form.get_by_label("Dịch vụ",exact=True).select_option(clinic.service_id)
            form.get_by_label("Ngày hẹn",exact=True).fill(BOOKING_DAY)
            form.get_by_role("button",name="09:00–09:30",exact=True).click()
            form.get_by_label("Lý do hẹn",exact=True).fill("Synthetic scheduled visit")
            save(page,"Tạo lịch hẹn")
            page.get_by_label("Ngày hẹn",exact=True).fill(BOOKING_DAY)
            page.get_by_role("button",name="Xác nhận",exact=True).click()
            save(page,"Xác nhận lịch hẹn")
            page.get_by_role("button",name="Đổi lịch",exact=True).click()
            form=page.get_by_role("dialog",name="Đổi lịch hẹn",exact=True)
            expect(form.get_by_label("Bác sĩ",exact=True)).to_have_value(str(clinic.accounts["doctor"]["staff_id"]))
            expect(form.get_by_label("Bệnh nhân",exact=True)).to_have_value(patient["id"])
            form.get_by_role("button",name="10:00–10:30",exact=True).click()
            form.get_by_label("Lý do hẹn",exact=True).fill("Synthetic rescheduled visit")
            save(page,"Đổi lịch hẹn")
            page.get_by_role("row").filter(has_text=clinic.names["scheduled"]).get_by_role("button",name="Tiếp nhận",exact=True).click()
            form=page.get_by_role("dialog",name="Tiếp nhận theo lịch hẹn",exact=True)
            expect(form.locator('select[name="guardian_id"] option')).to_have_count(2)
            form.get_by_label("Người giám hộ đã xác minh",exact=True).select_option(index=1)
            form.get_by_label("Điều dưỡng",exact=True).select_option(str(clinic.accounts["nurse"]["staff_id"]))
            form.get_by_label("Đã đối chiếu danh tính").check()
            save(page,"Tiếp nhận theo lịch hẹn")
            context.clear_cookies()
            login(page,ui,clinic,"nurse")
            page.goto(ui+"/#/staff/reception")
            page.get_by_role("button",name="Số đo",exact=True).click()
            page.get_by_role("button",name="Ghi số đo",exact=True).click()
            form=page.get_by_role("dialog",name="Ghi số đo",exact=True)
            form.get_by_label("Chiều cao (cm)",exact=True).fill("100")
            form.get_by_label("Cân nặng (kg)",exact=True).fill("15")
            save(page,"Ghi số đo")
            expect(page.get_by_role("dialog",name="Số đo thể chất").get_by_role("cell",name="15",exact=True)).to_be_visible()
            page.get_by_role("dialog",name="Số đo thể chất").get_by_role("button",name="Đóng",exact=True).click()
            page.goto(ui+"/#/staff/examinations")
            expect(page.get_by_text("Không có quyền truy cập",exact=True)).to_be_visible()
            context.clear_cookies()
            login(page,ui,clinic,"doctor2")
            page.goto(ui+"/#/staff/examinations")
            expect(page.get_by_role("button",name="Mở lượt khám",exact=True)).to_have_count(0)
            page.get_by_role("tab",name="Hồ sơ khám",exact=True).click()
            expect(page.get_by_role("button",name="Mở hồ sơ",exact=True)).to_have_count(0)
            context.clear_cookies()
            login(page,ui,clinic,"doctor")
            page.goto(ui+"/#/staff/examinations")
            page.get_by_role("row").filter(has_text=clinic.names["scheduled"]).get_by_role("button",name="Mở lượt khám",exact=True).click()
            record=page.get_by_role("dialog",name="Hồ sơ khám bệnh",exact=True)
            record.get_by_role("button",name="Bắt đầu khám",exact=True).click()
            save(page,"Bắt đầu khám")
            record.get_by_role("button",name="Ghi kết quả khám",exact=True).click()
            form=page.get_by_role("dialog",name="Ghi kết quả khám",exact=True)
            for label in ("Triệu chứng","Kết quả khám","Chẩn đoán do bác sĩ nhập","Hướng dẫn điều trị"):
                form.get_by_label(label,exact=True).fill("Synthetic scheduled clinician input")
            save(page,"Ghi kết quả khám")
            record.get_by_role("button",name="Chốt hồ sơ",exact=True).click()
            save(page,"Chốt hồ sơ và đơn thuốc")
            record.get_by_role("button",name="Hoàn tất lượt khám",exact=True).click()
            save(page,"Hoàn tất lượt khám")
            record.get_by_role("button",name="Tạo phiên bản công bố",exact=True).click()
            form=page.get_by_role("dialog",name="Rà soát và công bố hồ sơ",exact=True)
            form.get_by_label("Lý do công bố / cập nhật").fill("Synthetic scheduled publication")
            form.get_by_label("Tôi đã rà soát").check()
            save(page,"Rà soát và công bố hồ sơ","Xác nhận công bố")
            expect(record.get_by_text("Bản công bố 1",exact=False)).to_be_visible()

        finally:
            context.close();browser.close()

def error_retention_and_no_fallback(clinic,monkeypatch):
    with servers(monkeypatch) as (ui,root),sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True)
        context=browser.new_context(viewport={"width":390,"height":844})
        page=context.new_page()
        try:
            login(page,ui,clinic,"receptionist")
            page.get_by_role("button",name="Thêm bệnh nhân",exact=True).click()
            form=page.get_by_role("dialog",name="Tạo hồ sơ bệnh nhân",exact=True)
            form.get_by_label("Họ tên trẻ").fill(clinic.names["validation"])
            form.get_by_label("Ngày sinh",exact=True).fill("2099-01-01")
            form.get_by_label("Giới tính",exact=True).select_option("other")
            form.get_by_role("button",name="Lưu",exact=True).click()
            expect(form.get_by_role("alert")).to_be_visible()
            expect(form.get_by_role("alert")).to_be_focused()
            expect(form.get_by_label("Họ tên trẻ")).to_have_value(clinic.names["validation"])
            expect(form.get_by_label("Ngày sinh",exact=True)).to_have_attribute("aria-invalid","true")
            form.get_by_label("Ngày sinh",exact=True).fill("2020-01-01")
            save(page,"Tạo hồ sơ bệnh nhân")
            page.route("**/api/v1/clinic/patients?**",lambda route:route.abort())
            page.get_by_role("button",name="Tải lại",exact=True).click()
            expect(page.get_by_role("alert")).to_contain_text("Không kết nối được máy chủ")
            expect(page.get_by_role("button",name="Hồ sơ",exact=True)).to_have_count(0)
            page.unroute("**/api/v1/clinic/patients?**")
            page.get_by_role("button",name="Thử lại",exact=True).click()
            expect(page.get_by_role("row").filter(has_text=clinic.names["validation"])).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
        finally:
            context.close();browser.close()

def ensure_guardian(clinic,patient):
    response=clinic.request("receptionist","POST",f"/patients/{patient['id']}/guardians",
        {"full_name":clinic.names["guardian"],"relationship_type":"parent","verified":True,"is_primary":True})
    assert response.status_code==201
    return response.json()
