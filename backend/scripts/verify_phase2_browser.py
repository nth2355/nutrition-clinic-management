"""Opt-in browser verification on synthetic development data, never production.
Creates randomly credentialed synthetic accounts in memory; revokes/deactivates only those
accounts afterward, preserving audit history. Never writes passwords or browser storage.
Requires Chrome installed locally and the optional browser dependencies.
"""
import os
import secrets
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

from sqlalchemy import select, text
from sqlalchemy.engine import make_url
from playwright.sync_api import sync_playwright
import app.db.models
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.shared.models import User, Role
from app.modules.administration.models import Staff, StaffSchedule, Service
from app.modules.auth.passwords import hash_password
from app.modules.auth.security import revoke_sessions
from app.modules.auth.audit import audit
from app.modules.auth.policy import seed_permissions

ROOT = Path(__file__).resolve().parents[2]
API = "http://127.0.0.1:18112"
UI = "http://127.0.0.1:18443"


def main():
    settings = get_settings()
    url = make_url(settings.database_url)
    if (os.getenv("RUN_DEVELOPMENT_BROWSER_TESTS") != "1" or settings.app_env != "development"
            or url.database != "nurturecare" or url.host not in {"127.0.0.1", "localhost", "::1"}):
        raise SystemExit("Refusing browser verification: explicit local development opt-in required")
    for port in [18112, 18443]:
        with socket.socket() as probe:
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                raise SystemExit("Verification port is already in use; no process was stopped")
    suffix = secrets.token_hex(5)
    admin_name, employee_name = "phase2.e2e." + suffix, "phase2.employee." + suffix
    admin_password, temporary, final_password = (secrets.token_urlsafe(12) for _ in range(3))
    staff_name, service_code = "Synthetic E2E " + suffix, "E2E_" + suffix.upper()
    second_name = "phase2.second." + suffix
    stale_name = "phase2.stale." + suffix
    owned_users = []
    processes = []
    stage = "setup"
    passed = []
    artifact = ROOT / "frontend/.test-build/phase2"
    artifact.mkdir(parents=True, exist_ok=True)
    def done(name):
        passed.append(name); print("PASS:", name, flush=True)
    try:
        with SessionLocal() as db:
            assert db.scalar(text("SELECT version_num FROM alembic_version")) == "20261230_0003"
            seed_permissions(db)
            admin = User(login_name=admin_name, password_hash=hash_password(admin_password),
                         active=True, must_change_password=False)
            admin.roles = [db.scalar(select(Role).where(Role.code == "admin"))]
            db.add(admin); db.flush(); owned_users.append(admin.id)
            audit(db, "verification.account_created", "user", admin.id, admin.id)
            second = User(login_name=second_name, password_hash=hash_password(admin_password),
                          active=True, must_change_password=False)
            second.roles = list(admin.roles)
            db.add(second); db.flush(); owned_users.append(second.id)
            db.commit()
        env = os.environ.copy()
        env["CORS_ORIGINS"], env["PUBLIC_API_ORIGIN"] = UI, API
        processes.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app",
                                          "--host", "127.0.0.1", "--port", "18112"],
                                         cwd=ROOT / "backend", env=env,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)))
        env["VITE_API_BASE_URL"], env["PORT"] = API + "/api/v1", "18443"
        processes.append(subprocess.Popen([shutil.which("node"), "node_modules/vite/bin/vite.js",
                                          "--host", "127.0.0.1", "--port", "18443", "--strictPort"],
                                         cwd=ROOT / "frontend", env=env,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0)))
        for target in [API + "/api/v1/health/ready", UI]:
            for _ in range(150):
                if any(p.poll() is not None for p in processes):
                    raise RuntimeError("Verification server exited")
                try:
                    with urlopen(target, timeout=1) as response:
                        assert response.status == 200
                    break
                except OSError:
                    time.sleep(.1)
            else: raise RuntimeError("Server startup timeout")
        done("live backend startup and readiness 200")
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=True)
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            page = context.new_page()
            page.set_default_timeout(15000)
            stage = "login"
            page.goto(UI + "/#/staff/settings")
            page.get_by_role("button", name="Đăng nhập", exact=True).wait_for()
            assert not page.locator('input[name="login_name"]').evaluate("(e) => e.checkValidity()")
            page.locator('input[name="login_name"]').fill(admin_name)
            page.locator('input[name="password"]').fill(admin_password)
            page.get_by_role("button", name="Đăng nhập", exact=True).click()
            page.get_by_role("button", name="Tạo tài khoản", exact=True).wait_for()
            done("real database login and native form validation")
            stage = "session refresh"
            page.reload()
            page.get_by_role("button", name="Tạo tài khoản", exact=True).wait_for()
            assert page.evaluate("Object.keys(localStorage).length") == 0
            assert page.evaluate("Object.keys(sessionStorage).length") == 0
            assert get_settings().cookie_name not in page.evaluate("document.cookie")
            done("refresh restores HttpOnly session without web storage")
            stage = "cross-tab session change"
            page.get_by_role("button", name="Tạo tài khoản", exact=True).click()
            stale_dialog = page.get_by_role("dialog")
            stale_dialog.locator('input[name="login_name"]').fill(stale_name)
            stale_dialog.locator('input[name="temporary_password"]').fill(temporary)
            stale_dialog.get_by_label("Bác sĩ", exact=True).check()
            second_tab = context.new_page()
            second_tab.goto(UI)
            csrf_response = context.request.get(API + "/api/v1/auth/csrf", headers={"Origin": UI})
            assert csrf_response.status == 200
            response = context.request.post(API + "/api/v1/auth/login",
                headers={"Origin": UI, "X-CSRF-Token": csrf_response.json()["csrf_token"]},
                data={"login_name": second_name, "password": admin_password})
            assert response.status == 200
            stale_dialog.get_by_role("button", name="Xác nhận", exact=True).evaluate("(button) => button.click()")
            stale_dialog.wait_for(state="hidden")
            with SessionLocal() as db:
                stale = db.scalar(select(User).where(User.login_name == stale_name))
                if stale:
                    owned_users.append(stale.id)
                assert stale is None
            second_tab.close()
            done("cross-tab account switch discards stale form without creating an account")
            stage = "create employee"
            page.get_by_role("button", name="Tạo tài khoản", exact=True).click()
            dialog = page.get_by_role("dialog")
            dialog.locator('input[name="login_name"]').fill(employee_name)
            dialog.locator('input[name="temporary_password"]').fill(temporary)
            dialog.get_by_label("Bác sĩ", exact=True).check()
            dialog.get_by_role("button", name="Xác nhận", exact=True).click()
            dialog.wait_for(state="hidden")
            with SessionLocal() as db:
                employee = db.scalar(select(User).where(User.login_name == employee_name))
                assert employee and employee.must_change_password
                owned_users.append(employee.id)
            done("account creation persisted and temporary password required")
            stage = "permission UI"
            page.get_by_role("tab", name="Phân quyền", exact=True).click()
            page.get_by_text("Danh mục quyền hệ thống", exact=True).wait_for()
            page.get_by_text("Vai trò hệ thống", exact=True).first.wait_for()
            done("role and permission catalog loads from backend")
            stage = "staff"
            page.get_by_role("navigation").get_by_role("button", name="Nhân sự", exact=True).click()
            page.get_by_role("button", name="Thêm nhân viên", exact=True).click()
            dialog = page.get_by_role("dialog")
            dialog.locator('input[name="display_name"]').fill(staff_name)
            dialog.locator('input[name="job_title"]').fill("Synthetic clinician")
            stage = "same-account CSRF rotation preserves unsaved form"
            other_tab = context.new_page()
            other_tab.goto(UI)
            rotated = context.request.get(API + "/api/v1/auth/csrf", headers={"Origin": UI})
            assert rotated.status == 200
            dialog.get_by_role("button", name="Xác nhận", exact=True).evaluate("(button) => button.click()")
            dialog.get_by_role("alert").wait_for()
            assert dialog.locator('input[name="display_name"]').input_value() == staff_name
            with SessionLocal() as db:
                assert db.scalar(select(Staff).where(Staff.display_name == staff_name)) is None
            other_tab.close()
            dialog.get_by_role("button", name="Xác nhận", exact=True).click()
            done("same-account CSRF rotation preserves form and requires explicit retry")
            dialog.wait_for(state="hidden")
            page.get_by_text(staff_name, exact=True).wait_for()
            done("staff form persists real data")
            stage = "schedule"
            page.get_by_role("tab", name="Lịch làm việc", exact=True).click()
            page.get_by_role("button", name="Thêm lịch", exact=True).click()
            dialog = page.get_by_role("dialog")
            dialog.locator('select[name="staff_id"]').select_option(label=staff_name)
            dialog.locator('input[name="work_date"]').fill("2027-01-07")
            dialog.locator('input[name="start_time"]').fill("08:00")
            dialog.locator('input[name="end_time"]').fill("12:00")
            dialog.get_by_role("button", name="Xác nhận", exact=True).click()
            dialog.wait_for(state="hidden")
            page.get_by_text("08:00 – 12:00", exact=True).wait_for()
            done("schedule form persists real data")
            stage = "services"
            page.get_by_role("tab", name="Danh mục dịch vụ", exact=True).click()
            page.get_by_role("button", name="Tạo dịch vụ", exact=True).click()
            dialog = page.get_by_role("dialog")
            dialog.locator('input[name="code"]').fill(service_code)
            dialog.locator('input[name="name"]').fill("Synthetic service " + suffix)
            dialog.locator('select[name="category"]').select_option("nutrition")
            dialog.get_by_role("button", name="Xác nhận", exact=True).click()
            dialog.wait_for(state="hidden")
            page.get_by_text(service_code, exact=True).wait_for()
            page.screenshot(path=str(artifact / "administration-desktop.png"), full_page=True)
            done("service form persists real data and desktop layout renders")
            stage = "logout"
            page.get_by_role("button", name="Đăng xuất nhân viên", exact=True).first.click()
            page.get_by_role("button", name="Đăng nhập", exact=True).wait_for()
            done("logout returns to authenticated login boundary")
            stage = "forced password change"
            page.locator('input[name="login_name"]').fill(employee_name)
            page.locator('input[name="password"]').fill(temporary)
            page.get_by_role("button", name="Đăng nhập", exact=True).click()
            page.get_by_role("heading", name="Đổi mật khẩu tạm thời", exact=True).wait_for()
            page.locator('input[name="password"]').fill(temporary)
            page.locator('input[name="new_password"]').fill(final_password)
            page.locator('input[name="confirm"]').fill(final_password)
            page.get_by_role("button", name="Lưu mật khẩu", exact=True).click()
            page.get_by_role("navigation").wait_for()
            done("temporary password must change before business access")
            stage = "permission navigation"
            assert page.get_by_role("navigation").get_by_role("button", name="Cài đặt", exact=True).count() == 0
            page.goto(UI + "/#/staff/settings")
            page.get_by_text("Không có quyền truy cập", exact=True).wait_for()
            done("permission navigation and direct-route forbidden screen")
            stage = "customer demo boundary"
            page.goto(UI + "/#/customer/login")
            page.get_by_text("Cổng khách hàng chưa phát hành", exact=True).wait_for()
            assert page.locator('input[type="password"]').count() == 0
            done("customer demo login cannot bypass backend")
            page.get_by_role("button", name="Về Back Office", exact=True).click()
            page.set_viewport_size({"width": 390, "height": 844})
            page.screenshot(path=str(artifact / "staff-mobile.png"), full_page=True)
            stage = "backend unavailable"
            processes[0].terminate(); processes[0].wait(timeout=10)
            page.reload()
            page.get_by_role("button", name="Thử kết nối lại", exact=True).wait_for()
            assert page.get_by_role("navigation").count() == 0
            done("backend outage fails closed without mock fallback")
            context.close(); browser.close()
        print("Browser verification:", len(passed), "passed; 0 failed", flush=True)
    except Exception as exc:
        # Do not serialize Playwright call logs: fill arguments can contain passwords.
        raise SystemExit("Browser verification FAILED at " + stage + " (" + type(exc).__name__ + ")") from None
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate(); process.wait(timeout=10)
        with SessionLocal() as db:
            # Find only the exact synthetic account created by this invocation, even if UI failed after commit.
            employee = db.scalar(select(User).where(User.login_name == employee_name))
            if employee and employee.id not in owned_users: owned_users.append(employee.id)
            for identifier in owned_users:
                user = db.get(User, identifier)
                revoke_sessions(db, identifier)
                user.active, user.password_hash, user.roles = False, None, []
                audit(db, "verification.account_disabled", "user", identifier)
            for staff in db.scalars(select(Staff).where(Staff.display_name == staff_name)):
                staff.active = False
                for schedule in db.scalars(select(StaffSchedule).where(StaffSchedule.staff_id == staff.id)):
                    schedule.canceled = True
            for service in db.scalars(select(Service).where(Service.code == service_code)):
                service.active = False
            db.commit()
        print("Synthetic verification accounts disabled, sessions revoked; audit history preserved.", flush=True)


if __name__ == "__main__":
    main()
