
import hmac
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user, read_token
from app.models import Otp, User
from app.ratelimit import limit
from app.schemas import CompleteSignupIn, PhoneIn, UserOut, VerifyIn, VerifyOut
from app.logging_setup import mask, security_log
from app.security import (
    create_access_token,
    create_signup_token,
    decode_access_token,
    decode_signup_token,
    generate_code,
    hash_code,
)
from app.audit import record

router = APIRouter(prefix="/auth", tags=["auth"])


def set_login_cookie(response: Response, user: User) -> None:
    response.set_cookie(
        key="access_token",
        value=create_access_token(str(user.id), user.token_version),
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        max_age=60 * 30,
        path="/",
    )


def send_otp(db: Session, phone: str) -> None:
    window = datetime.now(timezone.utc) - timedelta(minutes=10)
    recent = db.scalar(
        select(func.count())
        .select_from(Otp)
        .where(Otp.phone == phone, Otp.created_at > window)
    )

    if recent >= 3:
        security_log.warning("otp_request_limit phone=%s", mask(phone))
        raise HTTPException(
            status_code=429,
            detail="Too many codes requested. Try again in a few minutes.",
        )

    db.execute(
        update(Otp)
        .where(Otp.phone == phone, Otp.used.is_(False))
        .values(used=True)
    )

    code = generate_code()

    db.add(
        Otp(
            phone=phone,
            code_hash=hash_code(code),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
        )
    )
    db.commit()

    if settings.show_otp_in_logs:
        print(f"OTP for {phone}: {code}")


@router.post("/start", dependencies=[Depends(limit("codes", 10, 60))])
def start(data: PhoneIn, db: Session = Depends(get_db)):
    send_otp(db, data.phone)
    return {"message": "Code sent"}


@router.post(
    "/verify-otp",
    response_model=VerifyOut,
    dependencies=[Depends(limit("verify", 20, 60))],
)
def verify_otp(data: VerifyIn, response: Response, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)

    otp = db.scalar(
        select(Otp)
        .where(
            Otp.phone == data.phone,
            Otp.used.is_(False),
            Otp.expires_at > now,
        )
        .order_by(Otp.expires_at.desc())
    )

    if not otp:
        security_log.warning("otp_no_valid_code phone=%s", mask(data.phone))
        raise HTTPException(status_code=400, detail="Invalid or expired code")

    if not hmac.compare_digest(otp.code_hash, hash_code(data.code)):
        otp.attempts += 1
        security_log.warning(
            "otp_wrong_code phone=%s attempts=%s", mask(data.phone), otp.attempts
        )
        if otp.attempts >= 5:
            otp.used = True
            security_log.warning("otp_locked phone=%s", mask(data.phone))
        db.commit()
        raise HTTPException(status_code=400, detail="Invalid or expired code")

    otp.used = True

    user = db.scalar(select(User).where(User.phone == data.phone))

    if user:
        user.is_verified = True
        record(db, user.id, "user.login", "user", user.id)
        db.commit()
        set_login_cookie(response, user)
        return VerifyOut(status="logged_in")

    db.commit()

    return VerifyOut(
        status="new_user",
        signup_token=create_signup_token(data.phone),
    )


@router.post(
    "/complete-signup",
    status_code=201,
    dependencies=[Depends(limit("signup", 10, 60))],
)
def complete_signup(data: CompleteSignupIn, db: Session = Depends(get_db)):
    phone = decode_signup_token(data.signup_token)

    if not phone:
        raise HTTPException(
            status_code=401,
            detail="Verification expired. Please start again.",
        )

    if db.scalar(select(User).where(User.phone == phone)):
        raise HTTPException(status_code=409, detail="Account already exists")

    user = User(
        first_name=data.first_name,
        last_name=data.last_name,
        phone=phone,
        role=data.role,
        is_verified=True,
    )

    db.add(user)
    db.flush()

    record(db, user.id, "user.signup", "user", user.id, user.role.value)

    db.commit()

    return {"message": "Account created"}


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    decoded = decode_access_token(read_token(request) or "")

    if decoded:
        user = db.get(User, uuid.UUID(decoded[0]))
        if user and user.token_version == decoded[1]:
            user.token_version += 1
            record(db, user.id, "user.logout", "user", user.id)
            db.commit()

    response.delete_cookie("access_token", path="/")
    return {"message": "Logged out"}
