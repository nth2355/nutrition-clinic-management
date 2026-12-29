import secrets
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.config import get_settings
from app.shared.models import User
from app.modules.administration.models import Staff
from .schemas import LoginBody, PasswordBody
from .passwords import hash_password, verify_password, hasher
from .audit import audit
from .policy import effective_permissions
from .security import (Identity, get_current_user, identity_data, find_session,
                       new_session, require_csrf, revoke_sessions, utcnow,
                       digest, throttle, check_origin)

router = APIRouter(prefix="/auth", tags=["authentication"])


@router.get("/csrf")
def csrf(request: Request, response: Response, db: Session = Depends(get_db)):
    check_origin(request)
    session = find_session(request, db, lock=True)
    if session:
        token = secrets.token_urlsafe(32)
        session.csrf_hash = digest(token)
    else:
        session, token = new_session(db, response)
    db.commit()
    return {"csrf_token": token, "session_context": str(session.id)}


@router.post("/login")
def login(body: LoginBody, request: Request, response: Response,
          old_session=Depends(require_csrf), db: Session = Depends(get_db)):
    name = body.login_name.strip().lower()
    throttle(db, request, name)
    user = db.scalar(select(User).where(func.lower(User.login_name) == name).with_for_update())
    valid = verify_password(user.password_hash if user else None, body.password.get_secret_value())
    staff = db.scalar(select(Staff).where(Staff.user_id == user.id)) if user else None
    if not valid or not user or not user.active or (staff and not staff.active):
        audit(db, "auth.login", "session", actor_id=user.id if user else None, outcome="failure")
        db.commit()
        raise HTTPException(401, "Invalid login credentials")
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hash_password(body.password.get_secret_value())
    old_session.revoked_at = utcnow()
    session, _ = new_session(db, response, user.id)
    audit(db, "auth.login", "session", actor_id=user.id)
    db.commit()
    return identity_data(Identity(user, session, {r.code for r in user.roles if r.code},
                                 effective_permissions(user)))


@router.get("/me")
def me(current: Identity = Depends(get_current_user)):
    return identity_data(current)


@router.post("/logout", status_code=204)
def logout(response: Response, current: Identity = Depends(get_current_user),
           checked=Depends(require_csrf), db: Session = Depends(get_db)):
    current.session.revoked_at = utcnow()
    audit(db, "auth.logout", "session", actor_id=current.user.id)
    db.commit()
    response.delete_cookie(get_settings().cookie_name, path="/",
                           secure=get_settings().secure_cookie, httponly=True, samesite="lax")


@router.post("/change-password")
def change_password(body: PasswordBody, request: Request, response: Response,
                    current: Identity = Depends(get_current_user),
                    checked=Depends(require_csrf), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.id == current.user.id).with_for_update()
                     .execution_options(populate_existing=True))
    # Serialize with account/session revocation, then refresh the original session.
    session = find_session(request, db, lock=True)
    staff = db.scalar(select(Staff).where(Staff.user_id == current.user.id)
                      .execution_options(populate_existing=True))
    if (not user or not user.active or (staff and not staff.active)
            or not session or session.user_id != user.id):
        raise HTTPException(401, "Authentication required")
    if not verify_password(user.password_hash, body.current_password.get_secret_value()):
        raise HTTPException(400, "Current password is incorrect")
    if body.new_password.get_secret_value() == body.current_password.get_secret_value():
        raise HTTPException(422, "Choose a different password")
    user.password_hash = hash_password(body.new_password.get_secret_value())
    user.must_change_password = False
    revoke_sessions(db, user.id)
    session, _ = new_session(db, response, user.id)
    audit(db, "auth.password_changed", "user", user.id, user.id)
    db.commit()
    return {"status": "password_changed"}
