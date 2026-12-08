
from typing import Literal
from pydantic import BaseModel, Field, EmailStr

class LoanCreate(BaseModel):
    customer_user_id: str
    amount: float = Field(gt=0)
    purpose: str
    duration_months: int = Field(gt=0)

class LoanUpdate(BaseModel):
    amount: float | None = Field(default=None, gt=0)
    purpose: str | None = None
    duration_months: int | None = Field(default=None, gt=0)

class UserCreate(BaseModel):
    email: EmailStr
    role: Literal["customer", "loan_officer", "auditor", "admin"]

class UserUpdate(BaseModel):
    email: EmailStr | None = None
    role: Literal["customer", "loan_officer", "auditor", "admin"] | None = None
    is_active: bool | None = None

class CustomerProfileCreate(BaseModel):
    user_id: str
    full_name: str
    phone_number: str
    address: str


class CustomerProfileUpdate(BaseModel):
    full_name: str | None = None
    phone_number: str | None = None
    address: str | None = None

class AuditLogCreate(BaseModel):
    actor_id: str
    action: str = Field(min_length=1)
    target_id: str