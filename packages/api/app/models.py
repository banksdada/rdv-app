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
    token_version: int = 0  # bumped on password change/reset: kills other sessions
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


class Order(SQLModel, table=True):
    __tablename__ = "orders"

    id: str = Field(default_factory=new_id, primary_key=True)
    user_id: str | None = Field(default=None, foreign_key="users.id", index=True)
    name: str = ""
    email: str = Field(index=True)
    phone: str = ""
    items: list = Field(default_factory=list, sa_column=Column(JSON))  # [{product_id,name,price_pence,qty}]
    total_pence: int = 0
    payment_method: str = "bank_transfer"  # bank_transfer | stripe (slice 7b)
    stripe_session_id: str = ""
    status: str = Field(default="awaiting_payment", index=True)  # awaiting_payment | paid | fulfilled | cancelled
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

    @property
    def reference(self) -> str:
        return f"RDV-{self.id[:8].upper()}"


class StudentProfile(SQLModel, table=True):
    __tablename__ = "student_profiles"

    user_id: str = Field(foreign_key="users.id", primary_key=True)
    year_group: str = ""
    subjects: list = Field(default_factory=list, sa_column=Column(JSON))
    target_grade: str = ""
    school: str = ""
    notes: str = ""
    updated_at: datetime = Field(default_factory=utcnow)


class Booking(SQLModel, table=True):
    __tablename__ = "bookings"

    id: str = Field(default_factory=new_id, primary_key=True)
    student_id: str = Field(foreign_key="users.id", index=True)
    tutor_id: str | None = Field(default=None, foreign_key="users.id", index=True)
    requested_by: str = Field(foreign_key="users.id", index=True)
    type: str = "one_to_one"  # taster | one_to_one | group
    subject: str = ""
    starts_at: datetime = Field(index=True)
    duration_minutes: int = 60
    meeting_link: str = ""
    whiteboard_link: str = ""
    status: str = Field(default="requested", index=True)  # requested | confirmed | completed | cancelled
    attendance: str = ""  # attended | late | absent
    reminder_sent_at: datetime | None = None
    notes: str = ""
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Question(SQLModel, table=True):
    __tablename__ = "questions"

    id: str = Field(default_factory=new_id, primary_key=True)
    subject: str = Field(index=True)
    level: str = Field(default="GCSE", index=True)  # KS2 | KS3 | GCSE | A-Level | BTEC | 11+
    board: str = ""  # AQA | Edexcel | OCR | Generic
    topic: str = Field(default="", index=True)
    tier: str = ""  # Foundation | Higher | ""
    year: int = 0
    type: str = "mcq"  # mcq | short
    prompt: str = ""
    options: list = Field(default_factory=list, sa_column=Column(JSON))
    answer: str = ""
    explanation: str = ""
    marks: int = 1
    active: bool = Field(default=True, index=True)
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)


class Attempt(SQLModel, table=True):
    __tablename__ = "attempts"

    id: str = Field(default_factory=new_id, primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    question_id: str = Field(foreign_key="questions.id", index=True)
    answer_given: str = ""
    correct: bool = False
    created_at: datetime = Field(default_factory=utcnow, index=True)


class Flashcard(SQLModel, table=True):
    __tablename__ = "flashcards"

    id: str = Field(default_factory=new_id, primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    front: str = ""
    back: str = ""
    topic: str = ""
    due_at: datetime = Field(default_factory=utcnow, index=True)
    interval_days: int = 1
    repetitions: int = 0
    ease: float = 2.5
    created_at: datetime = Field(default_factory=utcnow)


class RevisionPlan(SQLModel, table=True):
    __tablename__ = "revision_plans"

    id: str = Field(default_factory=new_id, primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    exam_date: datetime = Field(index=True)
    subjects: list = Field(default_factory=list, sa_column=Column(JSON))
    minutes_per_day: int = 60
    plan: list = Field(default_factory=list, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow)


class AnswerMark(SQLModel, table=True):
    __tablename__ = "answer_marks"

    id: str = Field(default_factory=new_id, primary_key=True)
    student_id: str = Field(foreign_key="users.id", index=True)
    subject: str = ""
    question: str = ""
    max_marks: int = 0
    score: int = 0
    summary: str = ""
    strengths: str = ""
    improvements: str = ""
    transcription: str = ""
    file_name: str = ""
    status: str = Field(default="ai_done", index=True)  # ai_done | reviewed
    tutor_note: str = ""
    created_at: datetime = Field(default_factory=utcnow, index=True)


class LearningResource(SQLModel, table=True):
    __tablename__ = "learning_resources"

    id: str = Field(default_factory=new_id, primary_key=True)
    title: str = Field(index=True)
    subject: str = Field(default="", index=True)
    level: str = ""
    description: str = ""
    file_name: str = ""      # stored upload name (empty for link-only resources)
    url: str = ""            # external link alternative
    uploaded_by: str = Field(foreign_key="users.id", index=True)
    created_at: datetime = Field(default_factory=utcnow, index=True)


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
