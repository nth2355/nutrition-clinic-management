"""Interactive first-admin bootstrap; never accepts passwords in argv or environment."""
import getpass
import re
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from fastapi import HTTPException
import app.db.models
from app.db.session import SessionLocal
from app.shared.models import User, Role
from app.modules.auth.policy import seed_permissions, security_lock
from app.modules.auth.passwords import hash_password
from app.modules.auth.audit import audit


def bootstrap(db, login_name, password):
    security_lock(db)
    seed_permissions(db)
    if db.scalar(select(User.id).where(User.roles.any(Role.code == "admin")).limit(1)):
        return False
    login_name = login_name.strip().lower()
    if not re.fullmatch(r"[a-z0-9_.-]{3,100}", login_name):
        raise ValueError("Invalid login name")
    if db.scalar(select(User.id).where(User.login_name == login_name)):
        raise ValueError("Account already exists; no password was changed")
    admin = db.scalar(select(Role).where(Role.code == "admin"))
    user = User(login_name=login_name, password_hash=hash_password(password),
                active=True, must_change_password=False)
    user.roles = [admin]
    db.add(user); db.flush()
    audit(db, "users.bootstrap", "user", user.id, user.id)
    return True


def main():
    with SessionLocal() as db:
        seed_permissions(db)
        if db.scalar(select(User.id).where(User.roles.any(Role.code == "admin")).limit(1)):
            db.commit()
            print("Administrator already exists. No account or password changed.")
            return
        db.commit()
        login_name = input("Administrator login name: ").strip()
        if not re.fullmatch(r"[a-zA-Z0-9_.-]{3,100}", login_name):
            raise SystemExit("Invalid login name. Use 3-100 letters, numbers, dots, underscores or hyphens.")
        password = getpass.getpass("Password (5-20 characters): ")
        confirmation = getpass.getpass("Confirm password: ")
        if password != confirmation:
            raise SystemExit("Passwords do not match")
        if not 5 <= len(password) <= 20:
            raise SystemExit("Password must contain 5 to 20 characters")
        try:
            created = bootstrap(db, login_name, password)
            db.commit()
        except HTTPException as exc:
            db.rollback()
            raise SystemExit(str(exc.detail)) from None
        except ValueError as exc:
            db.rollback()
            raise SystemExit(str(exc)) from None
        except IntegrityError:
            db.rollback()
            raise SystemExit("Account creation conflicted with an existing account") from None
        except Exception:
            db.rollback()
            raise SystemExit("Database bootstrap failed. Check DATABASE_URL and PostgreSQL connectivity.") from None
        finally:
            password = confirmation = ""
        print("Administrator created." if created else "Administrator already exists. No password changed.")


if __name__ == "__main__":
    main()
