
from typing import Literal
from pydantic import BaseModel, Field, EmailStr, field_validator

class LoanCreate(BaseModel):
    customer_user_id: str = Field(min_length=1)
    amount: float = Field(gt=0)
    purpose: str = Field(min_length=5, max_length=500)
    duration_months: int = Field(gt=0)

    @field_validator("customer_user_id", "purpose", mode="before")
    @classmethod
    def strip_whitespace(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value

class LoanUpdate(BaseModel):
    amount: float | None = Field(default=None, gt=0)
    purpose: str | None = Field(default=None, min_length=5, max_length=500)
    duration_months: int | None = Field(default=None, gt=0)

    @field_validator("purpose", mode="before")
    @classmethod
    def strip_whitespace(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value

class UserUpdate(BaseModel):
    email: EmailStr | None = None
    role: Literal["customer", "loan_officer", "auditor", "admin"] | None = None
    is_active: bool | None = None

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        if isinstance(value, str):
            return value.strip().lower()
        return value

class CustomerProfileCreate(BaseModel):
    user_id: str = Field(min_length=1)
    full_name: str = Field(min_length=2, max_length=100)
    phone_number: str = Field(min_length=7, max_length=20)
    address: str = Field(min_length=5, max_length=250)
    national_id: str = Field(default="00000-0000000-0", min_length=5, max_length=30)
    income: float | str = Field(default="0")

    @field_validator("user_id", "full_name", "phone_number", "address", "national_id", mode="before")
    @classmethod
    def strip_whitespace(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


class CustomerProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    phone_number: str | None = Field(default=None, min_length=7, max_length=20)
    address: str | None = Field(default=None, min_length=5, max_length=250)
    national_id: str | None = Field(default=None, min_length=5, max_length=30)
    income: float | str | None = Field(default=None)

    @field_validator("full_name", "phone_number", "address", "national_id", mode="before")
    @classmethod
    def strip_whitespace(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value

class AuditLogCreate(BaseModel):
    actor_id: str
    action: str = Field(min_length=1)
    target_id: str


class LoanDecisionRequest(BaseModel):
    officer_id: str = Field(min_length=1)
    decision: Literal["approved", "rejected"]
    decision_comment: str = Field(min_length=3, max_length=500)
