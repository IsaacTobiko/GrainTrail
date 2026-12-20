
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings


def generate_code() -> str:
    return f"{secrets.randbelow(10**6):06d}"


def hash_code(code: str) -> str:
    return hmac.new(
        settings.secret_key.encode(),
        code.encode(),
        hashlib.sha256,
    ).hexdigest()


def create_access_token(user_id: str, version: int = 0) -> str:
    payload = {
        "sub": user_id,
        "v": version,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_access_token(token: str) -> tuple[str, int] | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None

    if payload.get("purpose"):
        return None

    return payload["sub"], payload.get("v", 0)


def create_signup_token(phone: str) -> str:
    payload = {
        "sub": phone,
        "purpose": "signup",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_signup_token(token: str) -> str | None:
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None

    if payload.get("purpose") != "signup":
        return None

    return payload["sub"]
