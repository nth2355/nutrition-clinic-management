from clinic_support import clinic,database
from scripts.clinic_browser_flows import (
    walkin_record_publication, scheduled_reception_measurement_and_denials,
    error_retention_and_no_fallback)

def test_browser_walkin_record_publication(clinic,monkeypatch):
    walkin_record_publication(clinic,monkeypatch)

def test_browser_scheduled_reception_measurement_and_denials(clinic,monkeypatch):
    scheduled_reception_measurement_and_denials(clinic,monkeypatch)

def test_browser_error_retention_and_no_fallback(clinic,monkeypatch):
    error_retention_and_no_fallback(clinic,monkeypatch)

def test_browser_shared_guardian_and_profile_pagination(clinic,monkeypatch):
    from scripts.clinic_browser_flows import servers,login,save
    from playwright.sync_api import sync_playwright,expect
    from sqlalchemy.orm import Session
    from app.modules.clinic.models import VitalMeasurement
    from datetime import datetime,timezone,timedelta
    from uuid import UUID
    first=clinic.patient("Synthetic Shared One");second=clinic.patient("Synthetic Shared Two")
    guardian=clinic.request("receptionist","POST",f"/patients/{first['id']}/guardians",
        {"full_name":"Synthetic Shared Guardian","relationship_type":"parent","verified":True}).json()
    visit_id=clinic.assigned_visit(first["id"])
    with Session(clinic.engine) as db:
        for i in range(26):
            when=datetime.now(timezone.utc)-timedelta(days=i)
            db.add(VitalMeasurement(patient_id=UUID(first["id"]),visit_id=UUID(visit_id),recorded_by_id=clinic.accounts["doctor"]["id"],
                measured_at=when.date(),recorded_at=when,height_cm=100,weight_kg=10+i,note="Synthetic"))
        db.commit()
    with servers(monkeypatch) as (ui,root),sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True);context=browser.new_context();page=context.new_page()
        try:
            login(page,ui,clinic,"receptionist")
            page.get_by_role("row").filter(has_text=second["full_name"]).get_by_role("button",name="Hồ sơ",exact=True).click()
            profile=page.get_by_role("dialog",name="Hồ sơ · "+second["full_name"],exact=True)
            profile.get_by_role("button",name="Thêm người giám hộ",exact=True).click()
            form=page.get_by_role("dialog",name="Thêm người giám hộ",exact=True)
            form.get_by_label("Liên kết người giám hộ đã có").check()
            form.get_by_label("Tìm người giám hộ",exact=True).fill("Synthetic Shared")
            form.get_by_label("Người giám hộ đã có",exact=True).select_option(guardian["guardian_id"])
            form.get_by_label("Quan hệ",exact=True).select_option("parent")
            save(page,"Thêm người giám hộ")
            profile.get_by_role("button",name="Sửa người giám hộ",exact=True).click()
            form=page.get_by_role("dialog",name="Cập nhật người giám hộ",exact=True)
            form.get_by_label("Đã xác minh danh tính và quan hệ").check()
            save(page,"Cập nhật người giám hộ")
            expect(profile.get_by_text("Đã xác minh",exact=False)).to_be_visible()
            profile.get_by_role("button",name="Đóng",exact=True).click()
            context.clear_cookies();login(page,ui,clinic,"doctor")
            page.get_by_role("row").filter(has_text=first["full_name"]).get_by_role("button",name="Hồ sơ",exact=True).click()
            profile=page.get_by_role("dialog",name="Hồ sơ · "+first["full_name"],exact=True)
            profile.get_by_role("button",name="Trang sau",exact=True).first.click()
            expect(profile.get_by_role("cell",name="35",exact=True)).to_have_count(2)
        finally:
            context.close();browser.close()
