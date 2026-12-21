
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models import DealStatus, LoadStatus, Role

PHONE_PATTERN = r"^\+(254[17]|255[67])\d{8}$"
NAME_PATTERN = r"^[^<>]+$"
PLATE_PATTERN = r"^[A-Za-z0-9 \-]{3,20}$"

class VerifyOut(BaseModel):
    status: Literal["logged_in", "new_user"]
    signup_token: str | None = None


class CompleteSignupIn(BaseModel):
    signup_token: str
    first_name: str = Field(min_length=1, max_length=80, pattern=NAME_PATTERN)
    last_name: str = Field(min_length=1, max_length=80, pattern=NAME_PATTERN)
    role: Role


class PhoneIn(BaseModel):
    phone: str = Field(pattern=PHONE_PATTERN)


class VerifyIn(BaseModel):
    phone: str = Field(pattern=PHONE_PATTERN)
    code: str = Field(min_length=6, max_length=6)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    first_name: str
    last_name: str
    phone: str
    role: Role
    is_verified: bool


class DealCreate(BaseModel):
    maize_type: Literal["white", "yellow"]
    quantity_bags: int = Field(gt=0, le=100_000)
    price_per_bag: Decimal = Field(gt=0, le=100_000, max_digits=12, decimal_places=2)


class DealStatusUpdate(BaseModel):
    status: DealStatus


class PartyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    first_name: str
    last_name: str


class AddPartyIn(BaseModel):
    party: Literal["seller", "buyer"]
    phone: str = Field(pattern=PHONE_PATTERN)


class DealOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    broker_id: uuid.UUID
    maize_type: str
    quantity_bags: int
    price_per_bag: Decimal
    status: DealStatus
    created_at: datetime
    updated_at: datetime
    seller: PartyOut | None = None
    buyer: PartyOut | None = None

class LoadCreate(BaseModel):
    plate_number: str = Field(pattern=PLATE_PATTERN)  
    bags: int = Field(gt=0, le=100_000)
    transporter_phone: str | None = Field(default=None, pattern=PHONE_PATTERN)


class LoadStatusUpdate(BaseModel):
    status: LoadStatus
    reason: str | None = Field(default=None, max_length=200, pattern=r"^[^<>]*$")
    cost: Decimal | None = Field(default=None, ge=0, le=10_000_000, max_digits=12, decimal_places=2)


class LoadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    deal_id: uuid.UUID
    plate_number: str
    bags: int
    status: LoadStatus
    created_at: datetime
    stop_reason: str | None = None
    stop_cost: Decimal | None = None
    transporter: PartyOut | None = None
    
class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    action: str
    detail: str | None = None
    actor_id: uuid.UUID | None = None
    created_at: datetime
