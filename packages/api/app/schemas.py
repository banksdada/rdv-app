from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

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


class ChangePasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = Field(min_length=8, max_length=200)


class LinkStudentIn(BaseModel):
    student_email: EmailStr


# --- Orders (bank transfer now, Stripe later) --------------------------------

class OrderItemIn(BaseModel):
    product_id: str = Field(min_length=1, max_length=64)
    qty: int = Field(default=1, ge=1, le=99)


class OrderCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    phone: str = ""
    items: list[OrderItemIn] = Field(min_length=1, max_length=50)


class OrderOut(BaseModel):
    id: str
    reference: str
    name: str
    email: str
    phone: str
    items: list
    total_pence: int
    payment_method: str
    status: str
    created_at: datetime
    updated_at: datetime


class OrderStatusUpdate(BaseModel):
    status: str

    @field_validator("status")
    @classmethod
    def _status(cls, v: str) -> str:
        if v not in ("awaiting_payment", "paid", "fulfilled", "cancelled"):
            raise ValueError("invalid status")
        return v


class PaymentInstructions(BaseModel):
    method: str
    configured: bool
    reference: str = ""
    amount_pence: int = 0
    sort_code: str = ""
    account_name: str = ""
    account_number: str = ""
    note: str = ""


# --- Slice 3: profiles + bookings ---------------------------------------------

class ProfileIn(BaseModel):
    year_group: str = Field(default="", max_length=20)
    subjects: list[str] = []
    target_grade: str = Field(default="", max_length=20)
    school: str = Field(default="", max_length=160)
    notes: str = Field(default="", max_length=2000)


class ProfileOut(BaseModel):
    user_id: str
    year_group: str
    subjects: list
    target_grade: str
    school: str
    notes: str


class BookingCreate(BaseModel):
    student_id: str = Field(min_length=1, max_length=64)
    tutor_id: str | None = None
    type: str = "one_to_one"
    subject: str = Field(min_length=1, max_length=80)
    starts_at: datetime
    duration_minutes: int = Field(default=60, ge=15, le=480)
    notes: str = Field(default="", max_length=2000)

    @field_validator("type")
    @classmethod
    def _type(cls, v: str) -> str:
        if v not in ("taster", "one_to_one", "group"):
            raise ValueError("invalid booking type")
        return v


class BookingPatch(BaseModel):
    status: str | None = None
    meeting_link: str | None = None
    attendance: str | None = None

    @field_validator("status")
    @classmethod
    def _status(cls, v: str | None) -> str | None:
        if v is not None and v not in ("requested", "confirmed", "completed", "cancelled"):
            raise ValueError("invalid status")
        return v

    @field_validator("attendance")
    @classmethod
    def _attendance(cls, v: str | None) -> str | None:
        if v not in (None, "", "attended", "late", "absent"):
            raise ValueError("invalid attendance")
        return v


class BookingOut(BaseModel):
    id: str
    student_id: str
    student_name: str = ""
    tutor_id: str | None
    type: str
    subject: str
    starts_at: datetime
    duration_minutes: int
    meeting_link: str
    status: str
    attendance: str
    notes: str
    created_at: datetime


# --- Slice 5: AI study assistant ----------------------------------------------

class AiMessage(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(min_length=1, max_length=4000)


class AiChatIn(BaseModel):
    messages: list[AiMessage] = Field(min_length=1, max_length=20)


# --- Slice 4: question bank + practice + progress ------------------------------

class QuestionCreate(BaseModel):
    subject: str = Field(min_length=1, max_length=80)
    level: str = "GCSE"
    board: str = ""
    topic: str = Field(default="", max_length=120)
    tier: str = ""
    year: int = Field(default=0, ge=0, le=2100)
    type: str = "mcq"
    prompt: str = Field(min_length=1, max_length=4000)
    options: list[str] = []
    answer: str = Field(min_length=1, max_length=2000)
    explanation: str = Field(default="", max_length=4000)
    marks: int = Field(default=1, ge=1, le=100)
    active: bool = True

    @field_validator("level")
    @classmethod
    def _level(cls, v: str) -> str:
        if v not in ("KS2", "KS3", "GCSE", "A-Level", "BTEC", "11+"):
            raise ValueError("invalid level")
        return v

    @field_validator("type")
    @classmethod
    def _qtype(cls, v: str) -> str:
        if v not in ("mcq", "short"):
            raise ValueError("type must be mcq or short")
        return v

    @model_validator(mode="after")
    def _mcq_needs_options(self):
        if self.type == "mcq" and len(self.options) < 2:
            raise ValueError("mcq questions need at least 2 options")
        if self.type == "mcq" and self.answer not in self.options:
            raise ValueError("mcq answer must be one of the options")
        return self


class QuestionUpdate(BaseModel):
    subject: str | None = None
    level: str | None = None
    board: str | None = None
    topic: str | None = None
    tier: str | None = None
    year: int | None = None
    type: str | None = None
    prompt: str | None = None
    options: list[str] | None = None
    answer: str | None = None
    explanation: str | None = None
    marks: int | None = None
    active: bool | None = None


class QuestionOut(BaseModel):
    id: str
    subject: str
    level: str
    board: str
    topic: str
    tier: str
    year: int
    type: str
    prompt: str
    options: list
    answer: str
    explanation: str
    marks: int
    active: bool


class AttemptIn(BaseModel):
    answer: str = Field(min_length=1, max_length=2000)


class AttemptOut(BaseModel):
    correct: bool
    correct_answer: str
    explanation: str


# --- Slice 6: flashcards, planner, AI marking -----------------------------------

class FlashcardCreate(BaseModel):
    front: str = Field(min_length=1, max_length=2000)
    back: str = Field(min_length=1, max_length=4000)
    topic: str = Field(default="", max_length=120)


class FlashcardOut(BaseModel):
    id: str
    front: str
    back: str
    topic: str
    due_at: datetime
    interval_days: int
    repetitions: int


class FlashcardReview(BaseModel):
    grade: str  # again | remember

    @field_validator("grade")
    @classmethod
    def _grade(cls, v: str) -> str:
        if v not in ("again", "remember"):
            raise ValueError("grade must be again or remember")
        return v


class FlashcardGenerate(BaseModel):
    topic: str = Field(min_length=1, max_length=120)
    material: str = Field(min_length=100, max_length=20000)  # approved source material to ground generation


class PlannerGenerate(BaseModel):
    exam_date: datetime
    subjects: list[str] = Field(min_length=1, max_length=10)
    minutes_per_day: int = Field(default=60, ge=10, le=480)
    weak_topics: list[str] = []


class MarkOut(BaseModel):
    id: str
    student_id: str
    subject: str
    question: str
    max_marks: int
    score: int
    summary: str
    strengths: str
    improvements: str
    transcription: str
    status: str
    tutor_note: str
    created_at: datetime


class MarkReview(BaseModel):
    tutor_note: str = Field(default="", max_length=4000)


class ProductImport(BaseModel):
    products: list[ProductCreate] = Field(min_length=1, max_length=500)
