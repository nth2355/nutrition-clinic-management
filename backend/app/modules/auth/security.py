import hashlib
import secrets
from urllib.parse import urlsplit
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session
from app.core.config import get_settings
from app.db.session import get_db
from app.shared.models import User
from app.modules.administration.models import Staff
from .models import AuthSession, LoginThrottle
from .audit import audit
from .policy import effective_permissions


def utcnow():
    return datetime.now(timezone.utc)


def digest(value: str):
    return hashlib.sha256(value.encode()).hexdigest()


def set_cookie(response: Response, token: str, seconds: int):
    settings = get_settings()
    response.set_cookie(settings.cookie_name, token, max_age=seconds, httponly=True,
                        secure=settings.secure_cookie, samesite="lax", path="/")


def revoke_sessions(db, user_id):
    db.execute(update(AuthSession).where(AuthSession.user_id == user_id,
               AuthSession.revoked_at.is_(None)).values(revoked_at=utcnow()))


def new_session(db, response, user_id=None):
    now = utcnow()
    duration = timedelta(hours=get_settings().session_hours) if user_id else timedelta(minutes=15)
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    session = AuthSession(user_id=user_id, token_hash=digest(token), csrf_hash=digest(csrf),
                          expires_at=now + duration, last_seen_at=now)
    db.add(session)
    set_cookie(response, token, int(duration.total_seconds()))
    return session, csrf


def find_session(request: Request, db: Session, lock=False):
    token = request.cookies.get(get_settings().cookie_name, "")
    if len(token) != 43:
        return None
    stmt = select(AuthSession).where(AuthSession.token_hash == digest(token))
    if lock:
        stmt = stmt.with_for_update().execution_options(populate_existing=True)
    session = db.scalar(stmt)
    now = utcnow()
    if not session or session.revoked_at or session.expires_at <= now or (
            session.last_seen_at + timedelta(minutes=get_settings().session_idle_minutes) <= now):
        return None
    return session


def check_origin(request):
    settings = get_settings()
    origin = request.headers.get("origin")
    if not origin and request.method in {"GET", "HEAD"}:
        referer = urlsplit(request.headers.get("referer", ""))
        origin = f"{referer.scheme}://{referer.netloc}"
    if origin not in {*settings.cors_origin_list, settings.public_api_origin}:
        raise HTTPException(403, "Request origin is not allowed")


def require_csrf(request: Request, db: Session = Depends(get_db)):
    check_origin(request)
    session = find_session(request, db)
    supplied = request.headers.get("x-csrf-token", "")
    if not session or len(supplied) != 43 or not secrets.compare_digest(session.csrf_hash, digest(supplied)):
        raise HTTPException(403, "CSRF verification failed")
    return session


@dataclass
class Identity:
    user: User
    session: AuthSession
    roles: set[str]
    permissions: set[str]


def get_current_user(request: Request, db: Session = Depends(get_db)) -> Identity:
    session = find_session(request, db)
    if not session or not session.user_id:
        raise HTTPException(401, "Authentication required")
    user = db.get(User, session.user_id)
    staff = db.scalar(select(Staff).where(Staff.user_id == session.user_id))
    if not user or not user.active or (staff and not staff.active):
        raise HTTPException(401, "Authentication required")
    roles = {r.code for r in user.roles if r.code}
    permissions = effective_permissions(user)
    session.last_seen_at = utcnow()
    db.commit()
    return Identity(user, session, roles, permissions)


def identity_data(identity: Identity):
    return {"id": str(identity.user.id), "login_name": identity.user.login_name,
            "session_context": str(identity.session.id),
            "roles": sorted(identity.roles), "permissions": sorted(identity.permissions),
            "must_change_password": identity.user.must_change_password}


def require_any_permission(*codes):
    def dependency(request: Request, current: Identity = Depends(get_current_user),
                   db: Session = Depends(get_db)):
        if current.user.must_change_password:
            raise HTTPException(403, "Password change required")
        if "customer" in current.roles or not current.permissions.intersection(codes):
            raise HTTPException(403, "Permission denied")
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            require_csrf(request, db)
        return current
    return dependency


def require_permission(code):
    return require_any_permission(code)


def throttle(db, request, login_name):
    settings = get_settings()
    now = utcnow()
    keys = {digest("ip:" + (request.client.host if request.client else "unknown")): settings.login_ip_limit,
            digest("account:" + login_name): settings.login_account_limit}
    blocked = False
    for key in sorted(keys):
        db.execute(insert(LoginThrottle).values(key_hash=key, attempts=0, window_started_at=now)
                   .on_conflict_do_nothing(index_elements=["key_hash"]))
        bucket = db.scalar(select(LoginThrottle).where(LoginThrottle.key_hash == key).with_for_update())
        if (now - bucket.window_started_at).total_seconds() >= settings.login_window_seconds:
            bucket.attempts, bucket.window_started_at = 0, now
        blocked = blocked or bucket.attempts >= keys[key]
        bucket.attempts += 1
    if blocked:
        audit(db, "auth.login", "session", outcome="rate_limited")
        db.commit()
        raise HTTPException(429, "Too many login attempts", headers={"Retry-After": str(settings.login_window_seconds)})
