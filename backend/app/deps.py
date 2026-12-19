import uuid

from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security import decode_access_token
from app.logging_setup import security_log


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    token = request.cookies.get("access_token")
    if not token:
        header = request.headers.get("authorization", "")
        if header.lower().startswith("bearer "):
            token = header[7:]
    user_id = decode_access_token(token) if token else None
    if not user_id:
        security_log.warning("auth_failed path=%s", request.url.path)
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.get(User, uuid.UUID(user_id))
    if not user:
        security_log.warning("auth_failed path=%s", request.url.path)
        raise HTTPException(status_code=401, detail="User not found")
    return user