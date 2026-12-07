import hmac
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.models import Otp, User
from app.ratelimit import limit
from app.schemas import PhoneIn, SignupIn, TokenOut, UserOut, VerifyIn
from app.security import create_access_token, generate_code, hash_code

router = APIRouter(prefix="/auth", tags=["auth"])


def set_login_cookie(response: Response, user_id: str) -> None:
    response.set_cookie(
        key="access_token",
        value=create_access_token(user_id),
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
        raise HTTPException(
            status_code=429,
            detail="Too many codes requested. Try again in a few minutes.",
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
    print(f"OTP for {phone}: {code}")


@router.post(
    "/signup",
    status_code=201,
    dependencies=[Depends(limit("codes", 10, 60))],
)
def signup(data: SignupIn, db: Session = Depends(get_db)):
    if db.scalar(select(User).where(User.phone == data.phone)):
        raise HTTPException(status_code=409, detail="Phone already registered")
    db.add(
        User(
            first_name=data.first_name,
            last_name=data.last_name,
            phone=data.phone,
            role=data.role,
        )
    )
    db.commit()
    send_otp(db, data.phone)
    return {"message": "Code sent"}


@router.post("/login", dependencies=[Depends(limit("codes", 10, 60))])
def login(data: PhoneIn, db: Session = Depends(get_db)):
    if not db.scalar(select(User).where(User.phone == data.phone)):
        raise HTTPException(status_code=404, detail="Number not registered")
    send_otp(db, data.phone)
    return {"message": "Code sent"}


@router.post(
    "/verify-otp",
    response_model=TokenOut,
    dependencies=[Depends(limit("verify", 20, 60))],
)
def verify_otp(data: VerifyIn, response: Response, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    otp = db.scalar(
        select(Otp)
        .where(Otp.phone == data.phone, Otp.used.is_(False), Otp.expires_at > now)
        .order_by(Otp.expires_at.desc())
    )
    if not otp:
        raise HTTPException(status_code=400, detail="Invalid or expired code")
    if not hmac.compare_digest(otp.code_hash, hash_code(data.code)):
        otp.attempts += 1
        if otp.attempts >= 5:
            otp.used = True
        db.commit()
        raise HTTPException(status_code=400, detail="Invalid or expired code")
    otp.used = True
    user = db.scalar(select(User).where(User.phone == data.phone))
    user.is_verified = True
    db.commit()
    set_login_cookie(response, str(user.id))
    return TokenOut(access_token="")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/logout")
def logout(response: Response):
    response.delete_cookie("access_token", path="/")
    return {"message": "Logged out"}