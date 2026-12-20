
import uuid

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.logging_setup import security_log
from app.models import User
from app.security import decode_access_token


def read_token(request: Request) -> str | None:
    token = request.cookies.get("access_token")
    if not token:
        header = request.headers.get("authorization", "")
        if header.lower().startswith("bearer "):
            token = header[7:]
    return token


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = read_token(request)
    decoded = decode_access_token(token) if token else None

    if not decoded:
        security_log.warning("auth_failed path=%s", request.url.path)
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user_id, version = decoded
    user = db.get(User, uuid.UUID(user_id))

    if not user or user.token_version != version:
        security_log.warning("auth_failed path=%s", request.url.path)
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return user
