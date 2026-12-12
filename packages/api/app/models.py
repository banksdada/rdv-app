import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def new_id() -> str:
    return uuid.uuid4().hex


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Product(SQLModel, table=True):
    __tablename__ = "products"

    id: str = Field(default_factory=new_id, primary_key=True)
    name: str = Field(index=True)
    description: str = ""
    category: str = Field(index=True)
    subject: str = ""
    level: str = ""
    price_pence: int = 0  # minor units, never floats
    image_url: str = ""
    active: bool = Field(default=True, index=True)
    is_seed: bool = Field(default=False, index=True)  # demo data: purge before go-live
    sort_order: int = 0
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: str = Field(default_factory=new_id, primary_key=True)
    email: str = Field(unique=True, index=True)  # stored lowercased
    password_hash: str = ""
    display_name: str = ""
    role: str = Field(default="student", index=True)  # student | parent | tutor | admin
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class ParentStudentLink(SQLModel, table=True):
    __tablename__ = "parent_student_links"

    parent_id: str = Field(foreign_key="users.id", primary_key=True)
    student_id: str = Field(foreign_key="users.id", primary_key=True)
    created_at: datetime = Field(default_factory=utcnow)


class PasswordResetToken(SQLModel, table=True):
    __tablename__ = "password_reset_tokens"

    id: str = Field(default_factory=new_id, primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    token_hash: str = Field(index=True)
    expires_at: datetime = Field(index=True)
    used_at: datetime | None = None
    created_at: datetime = Field(default_factory=utcnow)


class ErrorLog(SQLModel, table=True):
    __tablename__ = "error_logs"

    id: str = Field(default_factory=new_id, primary_key=True)
    created_at: datetime = Field(default_factory=utcnow, index=True)
    method: str = ""
    path: str = Field(default="", index=True)
    status_code: int = 500
    user_label: str = "anonymous"  # "admin" when an admin credential was presented
    detail: str = ""
    trace: str = ""


class SiteSetting(SQLModel, table=True):
    __tablename__ = "site_settings"

    key: str = Field(primary_key=True)
    value: str = ""
    updated_at: datetime = Field(default_factory=utcnow)


class SuppressedEmail(SQLModel, table=True):
    __tablename__ = "suppressed_emails"

    email: str = Field(primary_key=True)  # lowercased
    reason: str = "bounced"
    created_at: datetime = Field(default_factory=utcnow)


class TasterRequest(SQLModel, table=True):
    __tablename__ = "taster_requests"

    id: str = Field(default_factory=new_id, primary_key=True)
    enquiry_type: str = "Tuition enquiry"
    name: str = Field(index=True)
    email: str = Field(index=True)
    phone: str = ""
    student_name: str = ""
    year_group: str = ""
    subjects: list = Field(default_factory=list, sa_column=Column(JSON))
    tuition_model: str = ""
    availability: list = Field(default_factory=list, sa_column=Column(JSON))
    learning_needs: str = ""
    status: str = Field(default="new", index=True)  # new | contacted | booked
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)
