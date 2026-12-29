"""Initialize the fixed permission catalog; never creates an account."""
import app.db.models
from app.db.session import SessionLocal
from app.modules.auth.policy import seed_permissions


def main():
    with SessionLocal() as db:
        seed_permissions(db)
        db.commit()
    print("Role and permission catalog initialized; no credentials created.")


if __name__ == "__main__":
    main()
