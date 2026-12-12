from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from .config import settings
from .security import email_domain_deliverable


class ProductOut(BaseModel):
    id: str
    name: str
    description: str
    category: str
    subject: str
    level: str
    price_pence: int
    image_url: str
    active: bool
    sort_order: int
    created_at: datetime
    updated_at: datetime


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str = ""
    category: str = Field(min_length=1, max_length=60)
    subject: str = ""
    level: str = ""
    price_pence: int = Field(default=0, ge=0)
    image_url: str = ""
    active: bool = True
    sort_order: int = 0


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    category: str | None = Field(default=None, min_length=1, max_length=60)
    subject: str | None = None
    level: str | None = None
    price_pence: int | None = Field(default=None, ge=0)
    image_url: str | None = None
    active: bool | None = None
    sort_order: int | None = None


class TasterCreate(BaseModel):
    enquiry_type: str = "Tuition enquiry"
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    phone: str = ""
    student_name: str = ""
    year_group: str = Field(min_length=1, max_length=20)
    subjects: list[str] = Field(min_length=1)
    tuition_model: str = ""
    availability: list[str] = []
    learning_needs: str = Field(default="", max_length=4000)

    @field_validator("email")
    @classmethod
    def _email_deliverable(cls, v: str) -> str:
        # Reject syntactically valid but nonexistent domains when the check is on.
        if settings.email_deliverability_check and not email_domain_deliverable(v):
            raise ValueError("email domain does not exist or cannot receive mail")
        return v

    @field_validator("enquiry_type")
    @classmethod
    def _enquiry_type(cls, v: str) -> str:
        if v not in ("Tuition enquiry", "Taster session"):
            raise ValueError("invalid enquiry_type")
        return v

    @field_validator("tuition_model")
    @classmethod
    def _tuition_model(cls, v: str) -> str:
        if v and v not in ("One-to-one", "Group", "Not sure yet"):
            raise ValueError("invalid tuition_model")
        return v


class TasterOut(BaseModel):
    id: str
    enquiry_type: str
    name: str
    email: str
    phone: str
    student_name: str
    year_group: str
    subjects: list
    tuition_model: str
    availability: list
    learning_needs: str
    status: str
    created_at: datetime
    updated_at: datetime


class MaintenanceUpdate(BaseModel):
    mode: str  # off | closed | readonly

    @field_validator("mode")
    @classmethod
    def _mode(cls, v: str) -> str:
        if v not in ("off", "closed", "readonly"):
            raise ValueError("mode must be off, closed or readonly")
        return v


class ErrorLogOut(BaseModel):
    id: str
    created_at: datetime
    method: str
    path: str
    status_code: int
    user_label: str
    detail: str
    trace: str


class TasterStatusUpdate(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def _status(cls, v: str) -> str:
        if v not in ("new", "contacted", "booked"):
            raise ValueError("invalid status")
        return v


# --- Slice 2 account auth ---------------------------------------------------

class RegisterIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)
    role: str = "student"  # student | parent only (self-serve)

    @field_validator("role")
    @classmethod
    def _role(cls, v: str) -> str:
        if v not in ("student", "parent"):
            raise ValueError("role must be student or parent")
        return v

    @field_validator("email")
    @classmethod
    def _email_deliverable(cls, v: str) -> str:
        if settings.email_deliverability_check and not email_domain_deliverable(v):
            raise ValueError("email domain does not exist or cannot receive mail")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=200)


class AdminUserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=200)
    role: str = "tutor"

    @field_validator("role")
    @classmethod
    def _role(cls, v: str) -> str:
        if v not in ("student", "parent", "tutor", "admin"):
            raise ValueError("invalid role")
        return v


class UserOut(BaseModel):
    id: str
    email: str
    display_name: str
    role: str
    is_active: bool
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ForgotIn(BaseModel):
    email: EmailStr


class ResetIn(BaseModel):
    token: str = Field(min_length=10)
    password: str = Field(min_length=8, max_length=200)


class LinkStudentIn(BaseModel):
    student_email: EmailStr
