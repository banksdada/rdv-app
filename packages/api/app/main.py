import time
import traceback
from contextlib import asynccontextmanager

from fastapi import APIRouter, Depends, FastAPI, File, Form, Header, Query, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from sqlmodel import Session, select
from starlette.middleware.base import BaseHTTPMiddleware

from . import ai as ai_module
from .config import settings
from .db import engine, get_session, init_db
from .models import AnswerMark, Attempt, LearningResource, Booking, ErrorLog, Flashcard, Order, Question, RevisionPlan, new_id, ParentStudentLink, PasswordResetToken, Product, SiteSetting, StudentProfile, TasterRequest, User, utcnow
from .schemas import (
    AdminUserCreate,
    FlashcardCreate,
    FlashcardGenerate,
    FlashcardOut,
    FlashcardReview,
    MarkOut,
    MarkReview,
    PlannerGenerate,
    AttemptIn,
    AttemptOut,
    QuestionCreate,
    QuestionOut,
    QuestionUpdate,
    AiChatIn,
    BookingCreate,
    BookingOut,
    BookingPatch,
    ChangePasswordIn,
    ProfileIn,
    ProfileOut,
    ErrorLogOut,
    ForgotIn,
    LinkStudentIn,
    LoginIn,
    OrderCreate,
    OrderOut,
    OrderStatusUpdate,
    PaymentInstructions,
    RegisterIn,
    ResetIn,
    TokenOut,
    UserOut,
    MaintenanceUpdate,
    ProductCreate,
    ProductImport,
    ProductOut,
    ProductUpdate,
    TasterCreate,
    TasterOut,
    TasterStatusUpdate,
)
from .auth import (
    get_current_user,
    hash_password,
    login_guard,
    make_access_token,
    make_reset_token,
    require_roles,
    token_hash,
    verify_password,
    decode_token,
)
from .security import client_ip, limiter, require_admin
from .seeds import seed_products

MAINTENANCE_KEY = "maintenance_mode"
_mode_cache: dict = {"mode": "off", "at": 0.0}


def maintenance_mode(session: Session) -> str:
    row = session.get(SiteSetting, MAINTENANCE_KEY)
    return row.value if row and row.value in ("off", "closed", "readonly") else "off"


def cached_maintenance_mode() -> str:
    now = time.time()
    if now - _mode_cache["at"] > 10:
        with Session(engine) as session:
            _mode_cache["mode"] = maintenance_mode(session)
        _mode_cache["at"] = now
    return _mode_cache["mode"]


class MaintenanceMiddleware(BaseHTTPMiddleware):
    """Item 8: closed = friendly 503 everywhere except health/admin;
    readonly = public reads only. Admin prefix always passes."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path == "/health" or path.startswith(settings.admin_prefix) or path == "/api/maintenance":
            return await call_next(request)
        mode = cached_maintenance_mode()
        if mode == "closed":
            return JSONResponse({"error": "Site maintenance", "detail": "closed"}, status_code=503)
        if mode == "readonly" and request.method != "GET":
            return JSONResponse({"error": "Read-only", "detail": "readonly"}, status_code=503)
        return await call_next(request)


class PublicPostRateLimitMiddleware(BaseHTTPMiddleware):
    """Item 1: per-IP rate limit + daily hard cap on public write endpoints."""

    async def dispatch(self, request: Request, call_next):
        # /api/auth/* and /api/ai/* have their own per-account limiters.
        if request.method == "POST" and request.url.path.startswith("/api/") and not request.url.path.startswith(("/api/auth/", "/api/ai/")):
            from fastapi import HTTPException

            try:
                limiter.check_public_post(client_ip(request))
            except HTTPException as exc:
                return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
        return await call_next(request)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if settings.seed_on_startup:
        with Session(engine) as session:
            seed_products(session)
    yield


production = settings.app_env == "production"
app = FastAPI(
    title="RDV Tutors API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url=None if production else "/docs",
    redoc_url=None if production else "/redoc",
    openapi_url=None if production else "/openapi.json",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["*"],
)
app.add_middleware(PublicPostRateLimitMiddleware)
app.add_middleware(MaintenanceMiddleware)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Item 2+5: log server errors (url, user, trace); visitors see a generic 500."""
    trace = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    user_label = "admin" if request.headers.get("authorization", "").startswith("Bearer ") else "anonymous"
    with Session(engine) as session:
        session.add(
            ErrorLog(
                method=request.method,
                path=request.url.path,
                status_code=500,
                user_label=user_label,
                detail=str(exc)[:500],
                trace=trace[-8000:],
            )
        )
        session.commit()
    return JSONResponse({"error": "Internal server error"}, status_code=500)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/maintenance")
def get_maintenance() -> dict:
    return {"mode": cached_maintenance_mode()}


# --- Public shop -----------------------------------------------------------

@app.get("/api/products", response_model=list[ProductOut])
def list_products(
    active_only: bool = Query(default=True),
    session: Session = Depends(get_session),
) -> list[Product]:
    stmt = select(Product).order_by(Product.sort_order, Product.name)
    if active_only:
        stmt = stmt.where(Product.active == True)  # noqa: E712
    return list(session.exec(stmt).all())


# --- Public enquiry intake -------------------------------------------------

def _log_background_failure(session: Session, path: str, detail: str) -> None:
    """Record a non-fatal background failure (e.g. email send) in the admin error log."""
    try:
        session.add(ErrorLog(method="SYSTEM", path=path, status_code=502, user_label="system", detail=detail[:500], trace=""))
        session.commit()
    except Exception:
        session.rollback()


@app.post("/api/taster-requests", response_model=TasterOut, status_code=201)
def create_taster_request(
    payload: TasterCreate, request: Request, session: Session = Depends(get_session)
) -> TasterRequest:
    # Item 1: never email the same address twice within the dedupe window.
    # Compared in Python: SQLite stores naive datetimes, Postgres aware ones.
    from datetime import timedelta, timezone

    latest = session.exec(
        select(TasterRequest)
        .where(TasterRequest.email == payload.email)
        .order_by(TasterRequest.created_at.desc())
    ).first()
    if latest:
        created = latest.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        if utcnow() - created < timedelta(minutes=settings.enquiry_dedupe_minutes):
            return JSONResponse(
                {"detail": "We already have an enquiry from this email. Please wait a few minutes."},
                status_code=429,
            )
    enquiry = TasterRequest(**payload.model_dump(), status="new")
    session.add(enquiry)
    session.commit()
    session.refresh(enquiry)
    if settings.admin_notify_email:
        try:
            from .mailer import send_email

            send_email(
                session, settings.admin_notify_email,
                "New website enquiry — RDV Tutors",
                f"New enquiry from {enquiry.name} ({enquiry.email})\n"
                f"Type: {enquiry.enquiry_type}\nStudent: {enquiry.student_name or '—'} · {enquiry.year_group or '—'} · {', '.join(enquiry.subjects or [])}\n"
                f"Model: {enquiry.tuition_model or '—'} · Availability: {', '.join(enquiry.availability or [])}\n"
                + (f"Notes: {enquiry.learning_needs}\n" if enquiry.learning_needs else "")
                + "See it in the Admin dashboard → Website enquiries.",
            )
        except Exception as exc:
            _log_background_failure(session, "/api/taster-requests", f"enquiry notification email failed: {type(exc).__name__}")
    return enquiry


# --- Slice 3: profiles + lesson bookings ------------------------------------

def _linked_student_ids(session: Session, parent_id: str) -> set[str]:
    return {link.student_id for link in session.exec(select(ParentStudentLink).where(ParentStudentLink.parent_id == parent_id)).all()}


def _booking_out(session: Session, booking: Booking) -> dict:
    student = session.get(User, booking.student_id)
    return {
        "id": booking.id, "student_id": booking.student_id,
        "student_name": student.display_name if student else "",
        "tutor_id": booking.tutor_id, "type": booking.type, "subject": booking.subject,
        "starts_at": booking.starts_at, "duration_minutes": booking.duration_minutes,
        "meeting_link": booking.meeting_link, "status": booking.status,
        "whiteboard_link": booking.whiteboard_link if booking.status == "confirmed" else "",
        "attendance": booking.attendance, "notes": booking.notes, "created_at": booking.created_at,
    }


@app.get("/api/profile/me", response_model=ProfileOut)
def get_my_profile(session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> StudentProfile:
    profile = session.get(StudentProfile, user.id)
    if profile is None:
        return StudentProfile(user_id=user.id)
    return profile


@app.put("/api/profile/me", response_model=ProfileOut)
def put_my_profile(payload: ProfileIn, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> StudentProfile:
    profile = session.get(StudentProfile, user.id)
    if profile is None:
        profile = StudentProfile(user_id=user.id, **payload.model_dump())
    else:
        for key, value in payload.model_dump().items():
            setattr(profile, key, value)
        profile.updated_at = utcnow()
    session.add(profile)
    session.commit()
    session.refresh(profile)
    return profile


@app.post("/api/bookings", status_code=201)
def create_booking(payload: BookingCreate, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> dict:
    from fastapi import HTTPException

    student = session.get(User, payload.student_id)
    if not student or student.role != "student":
        raise HTTPException(status_code=404, detail="Student not found")
    if payload.tutor_id:
        tutor = session.get(User, payload.tutor_id)
        if not tutor or tutor.role not in ("tutor", "admin"):
            raise HTTPException(status_code=422, detail="Tutor not found")
    allowed = user.role in ("tutor", "admin") or payload.student_id == user.id or payload.student_id in _linked_student_ids(session, user.id)
    if not allowed:
        raise HTTPException(status_code=403, detail="You can only book lessons for yourself or your linked children")
    booking = Booking(requested_by=user.id, **payload.model_dump())
    session.add(booking)
    session.commit()
    session.refresh(booking)
    return _booking_out(session, booking)


@app.get("/api/bookings/mine")
def my_bookings(session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> list[dict]:
    if user.role == "admin":
        stmt = select(Booking)
    elif user.role == "tutor":
        # Families do not pick a tutor, so unclaimed requests are open to every tutor.
        unclaimed = Booking.tutor_id.is_(None) & (Booking.status == "requested")
        stmt = select(Booking).where((Booking.tutor_id == user.id) | (Booking.requested_by == user.id) | unclaimed)
    elif user.role == "parent":
        stmt = select(Booking).where(Booking.student_id.in_(_linked_student_ids(session, user.id) or {""}))
    else:
        stmt = select(Booking).where(Booking.student_id == user.id)
    rows = list(session.exec(stmt.order_by(Booking.starts_at)).all())
    return [_booking_out(session, b) for b in rows]


@app.patch("/api/bookings/{booking_id}")
def patch_booking(booking_id: str, payload: BookingPatch, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> dict:
    from fastapi import HTTPException

    booking = session.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    is_staff = user.role in ("tutor", "admin")
    is_family = booking.student_id == user.id or booking.student_id in _linked_student_ids(session, user.id)
    if is_staff:
        if payload.status == "confirmed" and not booking.tutor_id and user.role == "tutor":
            booking.tutor_id = user.id
        if payload.status is not None:
            booking.status = payload.status
        if payload.meeting_link is not None:
            booking.meeting_link = payload.meeting_link
        if payload.attendance is not None:
            booking.attendance = payload.attendance
    elif is_family:
        if payload.meeting_link is not None or payload.attendance is not None or payload.status not in (None, "cancelled"):
            raise HTTPException(status_code=403, detail="Families can only cancel a lesson request")
        if payload.status == "cancelled":
            booking.status = "cancelled"
    else:
        raise HTTPException(status_code=403, detail="Forbidden")
    booking.updated_at = utcnow()
    session.add(booking)
    session.commit()
    session.refresh(booking)
    return _booking_out(session, booking)


# --- Enquiries (signed-in admin) -------------------------------------------

@app.get("/api/enquiries", response_model=list[TasterOut])
def list_enquiries(session: Session = Depends(get_session), user: User = Depends(require_roles("admin"))) -> list[TasterRequest]:
    return list(session.exec(select(TasterRequest).order_by(TasterRequest.created_at.desc())).all())


@app.patch("/api/enquiries/{enquiry_id}", response_model=TasterOut)
def update_enquiry(enquiry_id: str, payload: TasterStatusUpdate, session: Session = Depends(get_session), user: User = Depends(require_roles("admin"))) -> TasterRequest:
    from fastapi import HTTPException

    enquiry = session.get(TasterRequest, enquiry_id)
    if not enquiry:
        raise HTTPException(status_code=404, detail="Enquiry not found")
    enquiry.status = payload.status
    enquiry.updated_at = utcnow()
    session.add(enquiry)
    session.commit()
    session.refresh(enquiry)
    return enquiry


@app.post("/api/bookings/{booking_id}/whiteboard")
def start_whiteboard(booking_id: str, session: Session = Depends(get_session), user: User = Depends(require_roles("tutor", "admin"))) -> dict:
    """Create (once) the shared Excalidraw room for a confirmed lesson.

    The link is built the way Excalidraw builds its own: a random room id plus a
    random encryption key after the #, which the board server never sees.
    """
    import base64
    import secrets

    from fastapi import HTTPException

    booking = session.get(Booking, booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if user.role == "tutor" and booking.tutor_id != user.id:
        raise HTTPException(status_code=403, detail="Only the lesson's tutor can start its whiteboard")
    if booking.status != "confirmed":
        raise HTTPException(status_code=409, detail="Confirm the lesson before starting a whiteboard")
    board = settings.whiteboard_url.strip().rstrip("/")
    if not board:
        raise HTTPException(status_code=503, detail="The whiteboard is not set up yet")
    if not booking.whiteboard_link:
        room_id = secrets.token_hex(10)
        key = base64.urlsafe_b64encode(secrets.token_bytes(16)).decode().rstrip("=")
        booking.whiteboard_link = f"{board}/#room={room_id},{key}"
        booking.updated_at = utcnow()
        session.add(booking)
        session.commit()
        session.refresh(booking)
    return _booking_out(session, booking)


# --- Slice 4: question bank, practice, progress --------------------------------

def _norm(text: str) -> str:
    return " ".join(text.strip().lower().split())


@app.get("/api/questions", response_model=list[QuestionOut])
def list_questions(
    subject: str | None = Query(default=None),
    level: str | None = Query(default=None),
    topic: str | None = Query(default=None),
    board: str | None = Query(default=None),
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
) -> list[Question]:
    stmt = select(Question).where(Question.active == True)  # noqa: E712
    if subject:
        stmt = stmt.where(Question.subject == subject)
    if level:
        stmt = stmt.where(Question.level == level)
    if topic:
        stmt = stmt.where(Question.topic == topic)
    if board:
        stmt = stmt.where(Question.board == board)
    stmt = stmt.order_by(Question.subject, Question.topic, Question.id)
    return list(session.exec(stmt).all())


@app.post("/api/questions/{question_id}/attempts", response_model=AttemptOut, status_code=201)
def submit_attempt(question_id: str, payload: AttemptIn, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> dict:
    from fastapi import HTTPException

    question = session.get(Question, question_id)
    if not question or not question.active:
        raise HTTPException(status_code=404, detail="Question not found")
    correct = _norm(payload.answer) == _norm(question.answer)
    session.add(Attempt(user_id=user.id, question_id=question.id, answer_given=payload.answer, correct=correct))
    session.commit()
    return {"correct": correct, "correct_answer": question.answer, "explanation": question.explanation}


def _progress_for(session: Session, user_id: str) -> dict:
    attempts = list(session.exec(select(Attempt).where(Attempt.user_id == user_id)).all())
    by_subject: dict[str, dict] = {}
    by_topic: dict[tuple[str, str], dict] = {}
    for a in attempts:
        q = session.get(Question, a.question_id)
        if not q:
            continue
        for store, key in ((by_subject, q.subject), (by_topic, (q.subject, q.topic))):
            row = store.setdefault(key, {"attempts": 0, "correct": 0})
            row["attempts"] += 1
            row["correct"] += 1 if a.correct else 0
    weak = [
        {"subject": s, "topic": t_, **v, "accuracy": round(v["correct"] / v["attempts"], 2)}
        for (s, t_), v in by_topic.items() if v["attempts"] >= 2
    ]
    weak.sort(key=lambda r: (r["accuracy"], -r["attempts"]))
    total = len(attempts)
    correct = sum(1 for a in attempts if a.correct)
    return {
        "total_attempts": total,
        "correct": correct,
        "accuracy": round(correct / total, 2) if total else 0,
        "by_subject": {str(k): {**v, "accuracy": round(v["correct"] / v["attempts"], 2) if v["attempts"] else 0} for k, v in by_subject.items()},
        "weak_topics": weak[:5],
    }


@app.get("/api/progress/me")
def my_progress(session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> dict:
    return _progress_for(session, user.id)


@app.get("/api/progress/{user_id}")
def progress_for_user(user_id: str, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> dict:
    from fastapi import HTTPException

    allowed = (
        user.id == user_id
        or user.role in ("tutor", "admin")
        or (user.role == "parent" and user_id in _linked_student_ids(session, user.id))
    )
    if not allowed:
        raise HTTPException(status_code=403, detail="Forbidden")
    return _progress_for(session, user_id)


@app.get("/api/tutor/students")
def tutor_students(session: Session = Depends(get_session), user: User = Depends(require_roles("tutor", "admin"))) -> list[dict]:
    rows = []
    for student in session.exec(select(User).where(User.role == "student").order_by(User.display_name)).all():
        profile = session.get(StudentProfile, student.id)
        rows.append({
            "id": student.id, "name": student.display_name, "email": student.email,
            "year_group": profile.year_group if profile else "",
            "subjects": profile.subjects if profile else [],
        })
    return rows


@app.post("/api/questions", response_model=QuestionOut, status_code=201)
def tutor_create_question(payload: QuestionCreate, session: Session = Depends(get_session), user: User = Depends(require_roles("tutor", "admin"))) -> Question:
    question = Question(**payload.model_dump())
    session.add(question)
    session.commit()
    session.refresh(question)
    return question


# --- Slice 6: flashcards, planner, AI marking ----------------------------------

@app.post("/api/flashcards", response_model=FlashcardOut, status_code=201)
def create_flashcard(payload: FlashcardCreate, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> Flashcard:
    card = Flashcard(user_id=user.id, **payload.model_dump())
    session.add(card)
    session.commit()
    session.refresh(card)
    return card


@app.get("/api/flashcards/due", response_model=list[FlashcardOut])
def due_flashcards(limit: int = Query(default=50, le=100), session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> list[Flashcard]:
    return list(session.exec(select(Flashcard).where(Flashcard.user_id == user.id, Flashcard.due_at <= utcnow()).order_by(Flashcard.due_at).limit(limit)).all())


@app.get("/api/flashcards", response_model=list[FlashcardOut])
def my_flashcards(session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> list[Flashcard]:
    return list(session.exec(select(Flashcard).where(Flashcard.user_id == user.id).order_by(Flashcard.created_at.desc()).limit(200)).all())


@app.post("/api/flashcards/{card_id}/review", response_model=FlashcardOut)
def review_flashcard(card_id: str, payload: FlashcardReview, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> Flashcard:
    from datetime import timedelta
    from fastapi import HTTPException

    card = session.get(Flashcard, card_id)
    if not card or card.user_id != user.id:
        raise HTTPException(status_code=404, detail="Flashcard not found")
    if payload.grade == "again":
        card.repetitions = 0
        card.interval_days = 1
        card.ease = max(1.3, card.ease - 0.2)
    else:
        card.interval_days = 1 if card.repetitions == 0 else max(1, round(card.interval_days * card.ease))
        card.interval_days = min(card.interval_days, 90)
        card.repetitions += 1
        card.ease = min(2.8, card.ease + 0.05)
    card.due_at = utcnow() + timedelta(days=card.interval_days)
    session.add(card)
    session.commit()
    session.refresh(card)
    return card


@app.delete("/api/flashcards/{card_id}", status_code=204)
def delete_flashcard(card_id: str, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> None:
    from fastapi import HTTPException

    card = session.get(Flashcard, card_id)
    if not card or card.user_id != user.id:
        raise HTTPException(status_code=404, detail="Flashcard not found")
    session.delete(card)
    session.commit()


@app.post("/api/flashcards/generate", response_model=list[FlashcardOut], status_code=201)
def generate_flashcards(payload: FlashcardGenerate, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> list[Flashcard]:
    from fastapi import HTTPException

    if not settings.ai_api_key:
        raise HTTPException(status_code=503, detail="AI flashcard generation is being set up.")
    blocked = ai_module.ai_limiter.check(user.id)
    if blocked:
        raise HTTPException(status_code=429, detail=blocked)
    try:
        generated = ai_module.generate_flashcards(payload.topic, payload.material)
    except Exception:
        raise HTTPException(status_code=502, detail="AI generation unavailable right now. You can add cards manually.")
    cards = [Flashcard(user_id=user.id, front=str(c["front"])[:2000], back=str(c["back"])[:4000], topic=payload.topic) for c in generated]
    session.add_all(cards)
    session.commit()
    for c in cards:
        session.refresh(c)
    return cards


@app.post("/api/planner/generate")
def generate_plan(payload: PlannerGenerate, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> dict:
    from datetime import timedelta
    from fastapi import HTTPException

    today = utcnow().date()
    exam = payload.exam_date.date()
    if exam <= today:
        raise HTTPException(status_code=422, detail="Exam date must be in the future")
    days = (exam - today).days
    weak = [w.strip().lower() for w in payload.weak_topics if w.strip()]
    # Weighted rotation: weak-topic subjects get double slots (spec §3.6).
    def weight(subject: str) -> int:
        return 2 if any(w in subject.lower() for w in weak) else 1

    rotation: list[str] = []
    for s in payload.subjects:
        rotation.extend([s] * weight(s))
    plan = []
    for i in range(days):
        subject = rotation[i % len(rotation)]
        focus = ""
        for w in payload.weak_topics:
            if w.lower() in subject.lower():
                focus = w
        plan.append({"date": (today + timedelta(days=i)).isoformat(), "subject": subject, "minutes": payload.minutes_per_day, "focus": focus, "done": False})
    record = RevisionPlan(user_id=user.id, exam_date=payload.exam_date, subjects=payload.subjects, minutes_per_day=payload.minutes_per_day, plan=plan)
    session.add(record)
    session.commit()
    session.refresh(record)
    return {"id": record.id, "exam_date": record.exam_date, "subjects": record.subjects, "minutes_per_day": record.minutes_per_day, "plan": record.plan}


@app.get("/api/planner/me")
def my_latest_plan(session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> dict:
    from fastapi import HTTPException

    record = session.exec(select(RevisionPlan).where(RevisionPlan.user_id == user.id).order_by(RevisionPlan.created_at.desc())).first()
    if not record:
        raise HTTPException(status_code=404, detail="No revision plan yet")
    return {"id": record.id, "exam_date": record.exam_date, "subjects": record.subjects, "minutes_per_day": record.minutes_per_day, "plan": record.plan}


MARKING_EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}


def _visible_marking(session: Session, user: User, mark: AnswerMark) -> bool:
    if mark.student_id == user.id or user.role in ("tutor", "admin"):
        return True
    return user.role == "parent" and mark.student_id in _linked_student_ids(session, user.id)


@app.post("/api/marking", response_model=MarkOut, status_code=201)
async def create_marking(
    file: UploadFile = File(...),
    subject: str = Form(...),
    question: str = Form(...),
    max_marks: int = Form(default=6, ge=1, le=100),
    student_id: str = Form(default=""),
    session: Session = Depends(get_session),
    user: User = Depends(get_current_user),
) -> AnswerMark:
    import base64
    import pathlib as _pl
    from fastapi import HTTPException

    if user.role not in ("student", "parent", "tutor", "admin"):
        raise HTTPException(status_code=403, detail="Forbidden")
    if file.content_type not in MARKING_EXTENSIONS:
        raise HTTPException(status_code=422, detail="Please upload a JPG, PNG or WebP photo of your answer")
    data = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(data) > max_bytes:
        raise HTTPException(status_code=422, detail=f"Photo is too large (max {settings.max_upload_mb}MB)")
    if not settings.ai_api_key:
        raise HTTPException(status_code=503, detail="AI marking is being set up. Please show your answer to your tutor.")
    blocked = ai_module.ai_limiter.check(user.id)
    if blocked:
        raise HTTPException(status_code=429, detail=blocked)
    upload_dir = _pl.Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    stored_name = f"{new_id()}{MARKING_EXTENSIONS[file.content_type]}"
    (upload_dir / stored_name).write_bytes(data)
    data_uri = f"data:{file.content_type};base64,{base64.b64encode(data).decode()}"
    try:
        result = ai_module.mark_answer_image(data_uri, subject, question, max_marks)
        score = max(0, min(max_marks, int(result.get("score", 0))))
    except Exception:
        raise HTTPException(status_code=502, detail="AI marking could not read that photo. Try a clearer, well-lit image, or show it to your tutor.")
    target_student_id = student_id or user.id
    if target_student_id != user.id:
        allowed = user.role in ("tutor", "admin") or target_student_id in _linked_student_ids(session, user.id)
        if not allowed:
            raise HTTPException(status_code=403, detail="You can only submit marking for yourself or your linked children")
    mark = AnswerMark(
        student_id=target_student_id, subject=subject, question=question, max_marks=max_marks, score=score,
        summary=str(result.get("summary", ""))[:2000], strengths=str(result.get("strengths", ""))[:4000],
        improvements=str(result.get("improvements", ""))[:4000], transcription=str(result.get("transcription", ""))[:8000],
        file_name=stored_name,
    )
    session.add(mark)
    session.commit()
    session.refresh(mark)
    return mark


@app.get("/api/marking/mine", response_model=list[MarkOut])
def my_markings(session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> list[AnswerMark]:
    if user.role in ("tutor", "admin"):
        stmt = select(AnswerMark).order_by(AnswerMark.created_at.desc()).limit(100)
    elif user.role == "parent":
        stmt = select(AnswerMark).where(AnswerMark.student_id.in_(_linked_student_ids(session, user.id) or {""})).order_by(AnswerMark.created_at.desc())
    else:
        stmt = select(AnswerMark).where(AnswerMark.student_id == user.id).order_by(AnswerMark.created_at.desc())
    return list(session.exec(stmt).all())


@app.patch("/api/marking/{mark_id}/review", response_model=MarkOut)
def review_marking(mark_id: str, payload: MarkReview, session: Session = Depends(get_session), user: User = Depends(require_roles("tutor", "admin"))) -> AnswerMark:
    from fastapi import HTTPException

    mark = session.get(AnswerMark, mark_id)
    if not mark:
        raise HTTPException(status_code=404, detail="Marking not found")
    mark.tutor_note = payload.tutor_note
    mark.status = "reviewed"
    session.add(mark)
    session.commit()
    session.refresh(mark)
    return mark


# --- Slice 9-lite: lesson reminder emails (Coolify cron) ------------------------

@app.post("/api/internal/reminders/run")
def run_reminders(request: Request, x_cron_secret: str | None = Header(default=None, alias="X-Cron-Secret"), session: Session = Depends(get_session)) -> dict:
    import hmac as _hmac
    from datetime import timedelta

    from fastapi import HTTPException

    if not settings.cron_secret:
        raise HTTPException(status_code=503, detail="Reminders are not configured")
    if not x_cron_secret or not _hmac.compare_digest(x_cron_secret, settings.cron_secret):
        raise HTTPException(status_code=401, detail="Unauthorized")
    from .mailer import MailNotConfigured, SuppressedAddress, send_email

    now = utcnow()
    due = list(session.exec(
        select(Booking).where(
            Booking.status == "confirmed",
            Booking.reminder_sent_at == None,  # noqa: E712
            Booking.starts_at >= now,
            Booking.starts_at <= now + timedelta(hours=2),
        )
    ).all())
    sent, skipped = 0, []
    for booking in due:
        student = session.get(User, booking.student_id)
        if not student or not student.email:
            skipped.append({"booking_id": booking.id, "reason": "no student email"})
            continue
        when = booking.starts_at.strftime("%H:%M")
        try:
            send_email(
                session, student.email,
                f"Reminder: {booking.subject} lesson at {when}",
                f"Hi {student.display_name.split(' ')[0]},\n\nYour {booking.subject} lesson starts at {when} today." + (f"\nJoin here: {booking.meeting_link}" if booking.meeting_link else "") + "\n\n— RDV Tutors",
            )
        except SuppressedAddress:
            skipped.append({"booking_id": booking.id, "reason": "suppressed address"})
            continue
        except MailNotConfigured:
            skipped.append({"booking_id": booking.id, "reason": "mail not configured"})
            continue
        booking.reminder_sent_at = utcnow()
        session.add(booking)
        session.commit()
        sent += 1
    return {"sent": sent, "skipped": skipped}


# --- Slice 7 remainder: Stripe checkout (optional; bank transfer is the default)

@app.post("/api/orders/{order_id}/checkout-session")
def create_checkout_session(order_id: str, request: Request, session: Session = Depends(get_session)) -> dict:
    import stripe
    from fastapi import HTTPException

    if not settings.stripe_secret_key:
        raise HTTPException(status_code=503, detail="Card payments are being set up. Bank transfer is available at checkout.")
    order = session.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    stripe.api_key = settings.stripe_secret_key
    origin = request.headers.get("origin") or str(request.base_url).rstrip("/")
    try:
        checkout = stripe.checkout.Session.create(
            mode="payment",
            line_items=[{
                "price_data": {
                    "currency": "gbp",
                    "product_data": {"name": f"RDV Tutors order {order.reference}"},
                    "unit_amount": order.total_pence,
                },
                "quantity": 1,
            }],
            success_url=f"{origin}/shop?order=success",
            cancel_url=f"{origin}/shop?order=cancelled",
            metadata={"order_id": order.id},
        )
    except Exception:
        raise HTTPException(status_code=502, detail="Card checkout unavailable right now. Bank transfer is available at checkout.")
    order.payment_method = "stripe"
    order.stripe_session_id = checkout.id
    session.add(order)
    session.commit()
    return {"checkout_url": checkout.url, "session_id": checkout.id}


@app.post("/api/stripe/webhook")
async def stripe_webhook(request: Request, session: Session = Depends(get_session)) -> dict:
    import stripe
    from fastapi import HTTPException

    if not settings.stripe_webhook_secret:
        raise HTTPException(status_code=503, detail="Webhook not configured")
    stripe.api_key = settings.stripe_secret_key
    payload = await request.body()
    try:
        event = stripe.Webhook.construct_event(payload, request.headers.get("stripe-signature", ""), settings.stripe_webhook_secret)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid signature")
    if event["type"] == "checkout.session.completed":
        order_id = (event["data"]["object"].get("metadata") or {}).get("order_id")
        order = session.get(Order, order_id) if order_id else None
        if order and order.status == "awaiting_payment":
            order.status = "paid"
            order.payment_method = "stripe"
            order.updated_at = utcnow()
            session.add(order)
            session.commit()
    return {"received": True}


# --- Learning resources (uploads) ----------------------------------------------

@app.post("/api/resources", status_code=201)
async def create_resource(
    title: str = Form(...),
    subject: str = Form(default=""),
    level: str = Form(default=""),
    description: str = Form(default=""),
    url: str = Form(default=""),
    file: UploadFile | None = File(default=None),
    session: Session = Depends(get_session),
    user: User = Depends(require_roles("tutor", "admin")),
) -> dict:
    import pathlib as _pl
    from fastapi import HTTPException

    stored_name = ""
    if file is not None and file.filename:
        if file.content_type not in MARKING_EXTENSIONS and not (file.filename or "").lower().endswith((".pdf", ".doc", ".docx", ".txt")):
            raise HTTPException(status_code=422, detail="Unsupported file type")
        data = await file.read()
        if len(data) > settings.max_upload_mb * 1024 * 1024:
            raise HTTPException(status_code=422, detail=f"File too large (max {settings.max_upload_mb}MB)")
        suffix = _pl.Path(file.filename).suffix.lower() or ".bin"
        stored_name = f"{new_id()}{suffix}"
        upload_dir = _pl.Path(settings.upload_dir) / "resources"
        upload_dir.mkdir(parents=True, exist_ok=True)
        (upload_dir / stored_name).write_bytes(data)
    elif not url:
        raise HTTPException(status_code=422, detail="Attach a file or give a link (url)")
    resource = LearningResource(title=title, subject=subject, level=level, description=description,
                                  file_name=stored_name, url=url, uploaded_by=user.id)
    session.add(resource)
    session.commit()
    session.refresh(resource)
    return {"id": resource.id, "title": resource.title, "subject": resource.subject, "level": resource.level,
            "description": resource.description, "url": resource.url, "has_file": bool(resource.file_name),
            "created_at": resource.created_at}


@app.get("/api/resources")
def list_resources(session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> list[dict]:
    rows = list(session.exec(select(LearningResource).order_by(LearningResource.created_at.desc()).limit(200)).all())
    return [{"id": r.id, "title": r.title, "subject": r.subject, "level": r.level, "description": r.description,
             "url": r.url, "has_file": bool(r.file_name), "created_at": r.created_at} for r in rows]


@app.get("/api/resources/{resource_id}/download")
def download_resource(resource_id: str, session: Session = Depends(get_session), user: User = Depends(get_current_user)):
    import pathlib as _pl
    from fastapi import HTTPException

    resource = session.get(LearningResource, resource_id)
    if not resource or not resource.file_name:
        raise HTTPException(status_code=404, detail="Resource file not found")
    path = _pl.Path(settings.upload_dir) / "resources" / _pl.Path(resource.file_name).name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Resource file not found")
    return FileResponse(path, filename=resource.file_name)


@app.delete("/api/resources/{resource_id}", status_code=204)
def delete_resource(resource_id: str, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> None:
    import pathlib as _pl
    from fastapi import HTTPException

    resource = session.get(LearningResource, resource_id)
    if not resource or not (user.role == "admin" or resource.uploaded_by == user.id):
        raise HTTPException(status_code=404, detail="Resource not found")
    session.delete(resource)
    session.commit()
    if resource.file_name:
        (_pl.Path(settings.upload_dir) / "resources" / _pl.Path(resource.file_name).name).unlink(missing_ok=True)


# --- Orders: bank transfer now, Stripe later (slice 7) ----------------------

ORDER_TRANSITIONS = {
    "awaiting_payment": {"paid", "cancelled"},
    "paid": {"fulfilled", "cancelled"},
    "fulfilled": set(),
    "cancelled": set(),
}


def _bank_instructions(order: Order) -> PaymentInstructions:
    configured = bool(settings.bank_sort_code and settings.bank_account_number)
    return PaymentInstructions(
        method="bank_transfer",
        configured=configured,
        reference=order.reference,
        amount_pence=order.total_pence,
        sort_code=settings.bank_sort_code if configured else "",
        account_name=settings.bank_account_name if configured else "",
        account_number=settings.bank_account_number if configured else "",
        note="" if configured else "Bank details are being set up — we will email your payment instructions. Keep your reference safe.",
    )


@app.post("/api/orders", status_code=201)
def create_order(payload: OrderCreate, request: Request, session: Session = Depends(get_session)) -> dict:
    from fastapi import HTTPException

    # Prices always come from the database, never from the client.
    items = []
    total = 0
    for line in payload.items:
        product = session.get(Product, line.product_id)
        if not product or not product.active:
            raise HTTPException(status_code=404, detail="Product not found")
        items.append({"product_id": product.id, "name": product.name, "price_pence": product.price_pence, "qty": line.qty})
        total += product.price_pence * line.qty
    user_id = None
    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        try:
            user_id = decode_token(auth_header[7:], "access")["sub"]
        except Exception:
            user_id = None  # guest checkout remains possible
    order = Order(user_id=user_id, name=payload.name, email=payload.email.lower(), phone=payload.phone, items=items, total_pence=total)
    session.add(order)
    session.commit()
    session.refresh(order)
    return {"order": OrderOut(**order.model_dump(), reference=order.reference).model_dump(mode="json"), "payment_instructions": _bank_instructions(order)}


@app.get("/api/orders/me", response_model=list[OrderOut])
def my_orders(session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> list[Order]:
    return list(session.exec(select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc())).all())


# --- Slice 5: AI study assistant ----------------------------------------------

@app.post("/api/ai/chat")
def ai_chat(payload: AiChatIn, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> dict:
    from fastapi import HTTPException

    if not settings.ai_api_key:
        raise HTTPException(status_code=503, detail="The AI Study Assistant is being set up. Please ask your tutor in your next lesson.")
    blocked = ai_module.ai_limiter.check(user.id)
    if blocked:
        raise HTTPException(status_code=429, detail=blocked)
    profile = session.get(StudentProfile, user.id)
    messages = [m.model_dump() for m in payload.messages]
    if profile and (profile.year_group or profile.subjects):
        hint = f"Student context: year group {profile.year_group or 'unknown'}; subjects {', '.join(profile.subjects) or 'general'}."
        messages = [{"role": "system", "content": hint}] + messages
    try:
        reply = ai_module.chat_reply(messages)
    except Exception:
        raise HTTPException(status_code=502, detail="The AI assistant is unavailable right now. Please try again in a few minutes.")
    return {"reply": reply, "disclaimer": "AI-generated — check anything important with your tutor."}


# --- Account auth (slice 2) ------------------------------------------------

def _user_out(user: User) -> UserOut:
    # Attribute access (not model_dump): SQLModel instances expire on commit,
    # and model_dump() would then return {} for unloaded fields.
    return UserOut(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at,
    )


def _issue(user: User) -> TokenOut:
    return TokenOut(access_token=make_access_token(user), user=_user_out(user))


@app.post("/api/auth/register", response_model=TokenOut, status_code=201)
def register(payload: RegisterIn, request: Request, session: Session = Depends(get_session)) -> TokenOut:
    limiter.check_public_post(client_ip(request))
    email = payload.email.lower()
    if session.exec(select(User).where(User.email == email)).first():
        from fastapi import HTTPException

        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(email=email, password_hash=hash_password(payload.password), display_name=payload.name, role=payload.role)
    session.add(user)
    session.commit()
    session.refresh(user)
    return _issue(user)


@app.post("/api/auth/login", response_model=TokenOut)
def login(payload: LoginIn, request: Request, session: Session = Depends(get_session)) -> TokenOut:
    from fastapi import HTTPException

    ip = client_ip(request)
    email = payload.email.lower()
    if login_guard.is_locked(email, ip):
        raise HTTPException(status_code=429, detail="Too many failed attempts. Try again later.")
    user = session.exec(select(User).where(User.email == email)).first()
    if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
        login_guard.record_failure(email, ip)
        raise HTTPException(status_code=401, detail="Email or password is incorrect")
    login_guard.record_success(email, ip)
    return _issue(user)


@app.get("/api/auth/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> UserOut:
    return _user_out(user)


@app.post("/api/auth/change-password")
def change_password(payload: ChangePasswordIn, request: Request, session: Session = Depends(get_session), user: User = Depends(get_current_user)) -> dict:
    from fastapi import HTTPException

    ip = client_ip(request)
    if login_guard.is_locked(user.email, ip):
        raise HTTPException(status_code=429, detail="Too many failed attempts. Try again later.")
    if not verify_password(payload.current_password, user.password_hash):
        login_guard.record_failure(user.email, ip)
        # 400, not 401: the session is still valid.
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    login_guard.record_success(user.email, ip)
    user.password_hash = hash_password(payload.new_password)
    user.token_version = getattr(user, "token_version", 0) + 1
    user.updated_at = utcnow()
    session.add(user)
    session.commit()
    return {"changed": True}


@app.post("/api/auth/forgot-password")
def forgot_password(payload: ForgotIn, request: Request, session: Session = Depends(get_session)) -> dict:
    limiter.check_public_post(client_ip(request))
    email = payload.email.lower()
    user = session.exec(select(User).where(User.email == email)).first()
    if user:
        for old in session.exec(select(PasswordResetToken).where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at == None)).all():  # noqa: E712
            old.used_at = utcnow()
            session.add(old)
        token = make_reset_token(user)
        from datetime import timedelta

        session.add(PasswordResetToken(user_id=user.id, token_hash=token_hash(token), expires_at=utcnow() + timedelta(minutes=settings.reset_token_minutes)))
        session.commit()
        try:
            from .mailer import MailNotConfigured, send_email

            send_email(session, email, "Reset your RDV Tutors password", f"Use this link within {settings.reset_token_minutes} minutes: {settings.site_url}/reset-password?token={token}")
        except Exception as exc:
            # Caller still gets the generic response (no account enumeration),
            # but the failure is visible to admins in the error log.
            _log_background_failure(session, "/api/auth/forgot-password", f"reset email not sent: {type(exc).__name__}")
    return {"sent": True}  # always generic: no account enumeration


@app.post("/api/auth/reset-password")
def reset_password(payload: ResetIn, session: Session = Depends(get_session)) -> dict:
    from fastapi import HTTPException

    decode_token(payload.token, "reset")
    row = session.exec(select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash(payload.token))).first()
    if not row or row.used_at is not None or row.expires_at < utcnow().replace(tzinfo=row.expires_at.tzinfo):
        raise HTTPException(status_code=401, detail="Reset link is invalid or expired")
    user = session.get(User, row.user_id)
    if not user:
        raise HTTPException(status_code=401, detail="Reset link is invalid or expired")
    user.password_hash = hash_password(payload.password)
    user.token_version = getattr(user, "token_version", 0) + 1
    user.updated_at = utcnow()
    row.used_at = utcnow()
    session.add(user)
    session.add(row)
    session.commit()
    return {"reset": True}


@app.post("/api/auth/link-student")
def link_student(payload: LinkStudentIn, session: Session = Depends(get_session), parent: User = Depends(require_roles("parent"))) -> dict:
    from fastapi import HTTPException

    student = session.exec(select(User).where(User.email == payload.student_email.lower())).first()
    if not student or student.role != "student":
        raise HTTPException(status_code=404, detail="Student account not found")
    if session.get(ParentStudentLink, (parent.id, student.id)) is None:
        session.add(ParentStudentLink(parent_id=parent.id, student_id=student.id))
        session.commit()
    return {"linked": True, "student": _user_out(student)}


@app.get("/api/auth/my-students", response_model=list[UserOut])
def my_students(session: Session = Depends(get_session), parent: User = Depends(require_roles("parent"))) -> list[User]:
    links = session.exec(select(ParentStudentLink).where(ParentStudentLink.parent_id == parent.id)).all()
    return [session.get(User, link.student_id) for link in links if session.get(User, link.student_id)]


# --- Admin (env path + token + optional TOTP; slice 2 replaces with accounts)

admin = APIRouter(prefix=settings.admin_prefix, dependencies=[Depends(require_admin)])


@admin.get("/products", response_model=list[ProductOut])
def admin_list_products(session: Session = Depends(get_session)) -> list[Product]:
    return list(session.exec(select(Product).order_by(Product.sort_order, Product.name)).all())


@admin.post("/products", response_model=ProductOut, status_code=201)
def admin_create_product(payload: ProductCreate, session: Session = Depends(get_session)) -> Product:
    product = Product(**payload.model_dump())
    session.add(product)
    session.commit()
    session.refresh(product)
    return product


@admin.patch("/products/{product_id}", response_model=ProductOut)
def admin_update_product(product_id: str, payload: ProductUpdate, session: Session = Depends(get_session)) -> Product:
    product = session.get(Product, product_id)
    if not product:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Product not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(product, key, value)
    product.updated_at = utcnow()
    session.add(product)
    session.commit()
    session.refresh(product)
    return product


@admin.delete("/products/{product_id}", status_code=204)
def admin_delete_product(product_id: str, session: Session = Depends(get_session)) -> None:
    from fastapi import HTTPException

    product = session.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    session.delete(product)
    session.commit()


@admin.get("/taster-requests", response_model=list[TasterOut])
def admin_list_taster_requests(
    status: str | None = Query(default=None),
    session: Session = Depends(get_session),
) -> list[TasterRequest]:
    stmt = select(TasterRequest).order_by(TasterRequest.created_at.desc())
    if status:
        stmt = stmt.where(TasterRequest.status == status)
    return list(session.exec(stmt).all())


@admin.patch("/taster-requests/{request_id}", response_model=TasterOut)
def admin_update_taster_status(
    request_id: str, payload: TasterStatusUpdate, session: Session = Depends(get_session)
) -> TasterRequest:
    from fastapi import HTTPException

    enquiry = session.get(TasterRequest, request_id)
    if not enquiry:
        raise HTTPException(status_code=404, detail="Taster request not found")
    enquiry.status = payload.status
    enquiry.updated_at = utcnow()
    session.add(enquiry)
    session.commit()
    session.refresh(enquiry)
    return enquiry


@admin.get("/settings/maintenance")
def admin_get_maintenance(session: Session = Depends(get_session)) -> dict:
    return {"mode": maintenance_mode(session)}


@admin.patch("/settings/maintenance")
def admin_set_maintenance(payload: MaintenanceUpdate, session: Session = Depends(get_session)) -> dict:
    row = session.get(SiteSetting, MAINTENANCE_KEY)
    if row is None:
        session.add(SiteSetting(key=MAINTENANCE_KEY, value=payload.mode))
    else:
        row.value = payload.mode
        row.updated_at = utcnow()
        session.add(row)
    session.commit()
    _mode_cache.update(mode=payload.mode, at=0.0)  # expire cache now
    return {"mode": payload.mode}


@admin.post("/settings/purge-demo-data")
def admin_purge_demo_data(session: Session = Depends(get_session)) -> dict:
    """Remove every demo/seed product. Real products are never touched."""
    rows = list(session.exec(select(Product).where(Product.is_seed == True)).all())  # noqa: E712
    for row in rows:
        session.delete(row)
    session.commit()
    return {"deleted_seed_products": len(rows)}


@admin.post("/users", response_model=UserOut, status_code=201)
def admin_create_user(payload: AdminUserCreate, session: Session = Depends(get_session)) -> User:
    from fastapi import HTTPException

    email = payload.email.lower()
    if session.exec(select(User).where(User.email == email)).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    user = User(email=email, password_hash=hash_password(payload.password), display_name=payload.name, role=payload.role)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


@admin.get("/users", response_model=list[UserOut])
def admin_list_users(session: Session = Depends(get_session)) -> list[User]:
    return list(session.exec(select(User).order_by(User.created_at)).all())


@admin.get("/orders", response_model=list[OrderOut])
def admin_list_orders(status: str | None = Query(default=None), session: Session = Depends(get_session)) -> list[Order]:
    stmt = select(Order).order_by(Order.created_at.desc())
    if status:
        stmt = stmt.where(Order.status == status)
    return list(session.exec(stmt).all())


@admin.patch("/orders/{order_id}", response_model=OrderOut)
def admin_update_order_status(order_id: str, payload: OrderStatusUpdate, session: Session = Depends(get_session)) -> Order:
    from fastapi import HTTPException

    order = session.get(Order, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if payload.status not in ORDER_TRANSITIONS.get(order.status, set()):
        raise HTTPException(status_code=422, detail=f"Cannot move order from {order.status} to {payload.status}")
    order.status = payload.status
    order.updated_at = utcnow()
    session.add(order)
    session.commit()
    session.refresh(order)
    return order


@admin.post("/products/import")
def admin_import_products(payload: ProductImport, session: Session = Depends(get_session)) -> dict:
    """Bulk-create products (catalogue migration). Skips names that exist."""
    existing = {p.name for p in session.exec(select(Product)).all()}
    created = skipped = 0
    for item in payload.products:
        if item.name in existing:
            skipped += 1
            continue
        session.add(Product(**item.model_dump()))
        existing.add(item.name)
        created += 1
    session.commit()
    return {"created": created, "skipped": skipped}


@admin.get("/errors", response_model=list[ErrorLogOut])
def admin_list_errors(
    limit: int = Query(default=50, le=200),
    session: Session = Depends(get_session),
) -> list[ErrorLog]:
    return list(session.exec(select(ErrorLog).order_by(ErrorLog.created_at.desc()).limit(limit)).all())


@admin.post("/questions", response_model=QuestionOut, status_code=201)
def admin_create_question(payload: QuestionCreate, session: Session = Depends(get_session)) -> Question:
    question = Question(**payload.model_dump())
    session.add(question)
    session.commit()
    session.refresh(question)
    return question


@admin.get("/questions", response_model=list[QuestionOut])
def admin_list_questions(session: Session = Depends(get_session)) -> list[Question]:
    return list(session.exec(select(Question).order_by(Question.created_at)).all())


@admin.patch("/questions/{question_id}", response_model=QuestionOut)
def admin_update_question(question_id: str, payload: QuestionUpdate, session: Session = Depends(get_session)) -> Question:
    from fastapi import HTTPException

    question = session.get(Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(question, key, value)
    question.updated_at = utcnow()
    session.add(question)
    session.commit()
    session.refresh(question)
    return question


@admin.delete("/questions/{question_id}", status_code=204)
def admin_delete_question(question_id: str, session: Session = Depends(get_session)) -> None:
    from fastapi import HTTPException

    question = session.get(Question, question_id)
    if not question:
        raise HTTPException(status_code=404, detail="Question not found")
    session.delete(question)
    session.commit()


app.include_router(admin)
