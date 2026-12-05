from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field


class SignupIn(BaseModel):
    email: EmailStr
    full_name: str
    mobile_number: str | None = None
    delivery_address: str | None = None
    password: str = Field(min_length=12)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class OrderIn(BaseModel):
    total: Decimal
