import secrets
from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError, InvalidHashError
from fastapi import HTTPException

hasher = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1, type=Type.ID)
_dummy_hash = hasher.hash(secrets.token_urlsafe(32))


def validate_password(password: str) -> str:
    if not 5 <= len(password) <= 20:
        raise HTTPException(422, "Password must contain 5 to 20 characters")
    return password


def hash_password(password: str) -> str:
    return hasher.hash(validate_password(password))


def verify_password(encoded: str | None, password: str) -> bool:
    try:
        valid = hasher.verify(encoded or _dummy_hash, password)
        return bool(encoded) and valid
    except (VerificationError, InvalidHashError):
        return False
