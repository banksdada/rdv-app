"""Demo seed (local/preview only — never run in production).

Creates one account per role plus content across every portal area so the UX
can be walked through end to end. Idempotent: existing rows are kept.

    python -m app.seed_demo
"""

from datetime import timedelta

from sqlmodel import Session, select

from .auth import hash_password
from .db import engine, init_db
from .models import (
    AnswerMark,
    Attempt,
    Booking,
    Flashcard,
    Order,
    ParentStudentLink,
    Product,
    Question,
    RevisionPlan,
    StudentProfile,
    TasterRequest,
    User,
    utcnow,
)
from .seeds import seed_products

PASSWORD = "demo-pass-123"  # demo only

USERS = [
    ("demo-student@example.com", "Demo Student", "student"),
    ("demo-parent@example.com", "Demo Parent", "parent"),
    ("demo-tutor@example.com", "Demo Tutor", "tutor"),
    ("demo-admin@example.com", "Demo Admin", "admin"),
]

QUESTIONS = [
    {"subject": "Maths", "level": "GCSE", "board": "AQA", "topic": "Algebra", "tier": "Higher", "type": "mcq",
     "prompt": "Simplify: 3x + 5x - 2x", "options": ["6x", "10x", "x"], "answer": "6x",
     "explanation": "Collect like terms: 3 + 5 - 2 = 6, so 6x."},
    {"subject": "Maths", "level": "GCSE", "board": "Edexcel", "topic": "Algebra", "tier": "Higher", "type": "short",
     "prompt": "Solve 6x = 252. Give x.", "answer": "42",
     "explanation": "Divide both sides by 6: x = 252 ÷ 6 = 42."},
    {"subject": "Biology", "level": "GCSE", "board": "AQA", "topic": "Homeostasis", "type": "mcq",
     "prompt": "Which organ produces insulin?", "options": ["Liver", "Pancreas", "Kidney"], "answer": "Pancreas",
     "explanation": "The pancreas releases insulin when blood glucose gets too high."},
    {"subject": "Biology", "level": "GCSE", "board": "OCR", "topic": "Homeostasis", "type": "short",
     "prompt": "Name the hormone that lowers blood glucose.", "answer": "Insulin",
     "explanation": "Insulin converts glucose to glycogen for storage."},
    {"subject": "English", "level": "GCSE", "board": "AQA", "topic": "Reading", "tier": "Higher", "type": "mcq",
     "prompt": "Which word best shows a menacing mood?", "options": ["Gentle", "Looming", "Cheerful"], "answer": "Looming",
     "explanation": "\"Looming\" suggests something large and threatening approaching."},
    {"subject": "Chemistry", "level": "GCSE", "board": "AQA", "topic": "Electrolysis", "type": "short",
     "prompt": "In electrolysis of water, which gas forms at the positive electrode?", "answer": "Oxygen",
     "explanation": "Oxygen is produced at the anode (positive electrode)."},
    {"subject": "Maths", "level": "KS3", "topic": "Number", "type": "mcq",
     "prompt": "What is 9 × 8?", "options": ["72", "81", "63"], "answer": "72",
     "explanation": "9 × 8 = 72."},
    {"subject": "Physics", "level": "GCSE", "board": "Edexcel", "topic": "Forces", "type": "short",
     "prompt": "State Newton's second law in words (mention force, mass and acceleration).",
     "answer": "Force equals mass times acceleration",
     "explanation": "F = ma: bigger force or smaller mass means bigger acceleration."},
]


def _get_or_create_user(session: Session, email: str, name: str, role: str) -> User:
    user = session.exec(select(User).where(User.email == email)).first()
    if user:
        return user
    user = User(email=email, password_hash=hash_password(PASSWORD), display_name=name, role=role)
    session.add(user)
    session.commit()
    session.refresh(user)
    return user


def seed_demo(session: Session) -> dict:
    counts = {"users": 0, "questions": 0, "bookings": 0, "flashcards": 0, "attempts": 0}
    users = {}
    for email, name, role in USERS:
        before = session.exec(select(User).where(User.email == email)).first()
        users[role] = _get_or_create_user(session, email, name, role)
        if not before:
            counts["users"] += 1
    student, parent, tutor = users["student"], users["parent"], users["tutor"]

    seed_products(session)

    # Parent <-> student link
    if session.get(ParentStudentLink, (parent.id, student.id)) is None:
        session.add(ParentStudentLink(parent_id=parent.id, student_id=student.id))

    # Student profile
    if session.get(StudentProfile, student.id) is None:
        session.add(StudentProfile(
            user_id=student.id, year_group="Year 11",
            subjects=["Maths", "Biology", "English"], target_grade="8", school="Demo School",
        ))

    # Questions
    questions = []
    for row in QUESTIONS:
        existing = session.exec(select(Question).where(Question.prompt == row["prompt"])).first()
        if existing:
            questions.append(existing)
            continue
        q = Question(**row)
        session.add(q)
        questions.append(q)
        counts["questions"] += 1
    session.commit()
    for q in questions:
        session.refresh(q)

    # Attempts: strong on Capitals-style MCQ, weaker on Algebra/Homeostasis -> weak topics show
    demo_attempts = [(questions[0], "6x", True), (questions[2], "Pancreas", True), (questions[4], "Looming", True),
                     (questions[1], "41", False), (questions[3], "Adrenaline", False), (questions[6], "72", True)]
    have_attempts = session.exec(select(Attempt).where(Attempt.user_id == student.id)).first()
    if not have_attempts:
        for q, answer, correct in demo_attempts:
            session.add(Attempt(user_id=student.id, question_id=q.id, answer_given=answer, correct=correct))
            counts["attempts"] += 1
        session.commit()

    # Bookings: one requested, one confirmed with Meet link, one completed
    now = utcnow()
    demo_bookings = [
        {"type": "one_to_one", "subject": "Maths", "starts_at": now + timedelta(days=3), "duration_minutes": 60,
         "status": "requested", "meeting_link": "", "attendance": "", "notes": "Working on algebra."},
        {"type": "one_to_one", "subject": "Biology", "starts_at": now + timedelta(days=5), "duration_minutes": 60,
         "status": "confirmed", "meeting_link": "https://meet.google.com/abc-defg-hij", "attendance": "", "notes": ""},
        {"type": "group", "subject": "English", "starts_at": now - timedelta(days=4), "duration_minutes": 60,
         "status": "completed", "meeting_link": "https://meet.google.com/xyz-abcd-efg", "attendance": "attended", "notes": ""},
    ]
    for row in demo_bookings:
        existing = session.exec(select(Booking).where(
            Booking.student_id == student.id, Booking.subject == row["subject"], Booking.type == row["type"],
        )).first()
        if not existing:
            session.add(Booking(student_id=student.id, tutor_id=tutor.id, requested_by=parent.id, **row))
            counts["bookings"] += 1
    session.commit()

    # Flashcards: two due now, three scheduled ahead
    demo_cards = [
        ("What is 9 × 8?", "72", "Number", 0),
        ("Which organ produces insulin?", "Pancreas", "Homeostasis", 0),
        ("Define electrolysis.", "Using electricity to break down a compound.", "Chemistry", 2),
        ("F = ?", "m × a (force = mass × acceleration)", "Forces", 4),
        ("Sum of angles in a triangle?", "180°", "Geometry", 1),
    ]
    for front, back, topic, due_days in demo_cards:
        existing = session.exec(select(Flashcard).where(Flashcard.user_id == student.id, Flashcard.front == front)).first()
        if not existing:
            session.add(Flashcard(user_id=student.id, front=front, back=back, topic=topic, due_at=now + timedelta(days=due_days)))
            counts["flashcards"] += 1
    session.commit()

    # Revision plan (next 7 days toward a mock exam date)
    if not session.exec(select(RevisionPlan).where(RevisionPlan.user_id == student.id)).first():
        exam = now + timedelta(days=30)
        plan = [
            {"date": (now.date() + timedelta(days=i)).isoformat(), "subject": ["Maths", "Biology", "Maths", "English"][i % 4],
             "minutes": 45, "focus": "Algebra" if i % 2 == 0 else "", "done": False}
            for i in range(7)
        ]
        session.add(RevisionPlan(user_id=student.id, exam_date=exam, subjects=["Maths", "Biology", "English"], minutes_per_day=45, plan=plan))

    # Sample AI markings: one awaiting review, one tutor-reviewed
    demo_marks = [
        {"subject": "Maths", "question": "Solve 6x = 252", "max_marks": 2, "score": 1,
         "summary": "Good method, arithmetic slip at the end.", "strengths": "Correct first step",
         "improvements": "Double-check division", "transcription": "x = 252 ÷ 6 = 41",
         "status": "ai_done", "tutor_note": ""},
        {"subject": "Biology", "question": "Explain homeostasis (6 marks)", "max_marks": 6, "score": 4,
         "summary": "Solid answer with the key hormone named.", "strengths": "Insulin role explained",
         "improvements": "Mention negative feedback explicitly", "transcription": "Insulin lowers blood glucose...",
         "status": "reviewed", "tutor_note": "Nearly there — add 'negative feedback' for the final mark."},
    ]
    for row in demo_marks:
        existing = session.exec(select(AnswerMark).where(AnswerMark.student_id == student.id, AnswerMark.question == row["question"])).first()
        if not existing:
            session.add(AnswerMark(student_id=student.id, file_name="demo-photo.jpg", **row))

    # Sample enquiries
    demo_enquiries = [
        {"name": "Demo Parent", "email": "demo-parent@example.com", "phone": "0151 923 7723",
         "student_name": "Demo Student", "year_group": "Year 11", "subjects": ["Maths", "Biology"],
         "tuition_model": "One-to-one", "availability": ["Tuesday evenings"], "status": "new"},
        {"name": "Another Parent", "email": "another-parent@example.com", "student_name": "Demo Sibling",
         "year_group": "Year 8", "subjects": ["English"], "tuition_model": "Group", "status": "contacted"},
    ]
    for row in demo_enquiries:
        existing = session.exec(select(TasterRequest).where(TasterRequest.email == row["email"], TasterRequest.student_name == row["student_name"])).first()
        if not existing:
            session.add(TasterRequest(enquiry_type="Taster session", **row))

    # Sample orders (one awaiting bank payment, one paid)
    product = session.exec(select(Product).where(Product.active == True)).first()  # noqa: E712
    if product and not session.exec(select(Order).where(Order.email == "demo-parent@example.com")).first():
        price = product.price_pence
        session.add(Order(user_id=parent.id, name="Demo Parent", email="demo-parent@example.com", phone="0151 923 7723",
                            items=[{"product_id": product.id, "name": product.name, "price_pence": price, "qty": 1}],
                            total_pence=price, payment_method="bank_transfer", status="awaiting_payment"))
        session.add(Order(user_id=parent.id, name="Demo Parent", email="demo-parent@example.com",
                            items=[{"product_id": product.id, "name": product.name, "price_pence": price, "qty": 2}],
                            total_pence=price * 2, payment_method="bank_transfer", status="paid"))
    session.commit()
    return counts


if __name__ == "__main__":
    init_db()
    with Session(engine) as session:
        result = seed_demo(session)
    print(f"demo seed done: {result}")
    print("logins (demo only): demo-student@ / demo-parent@ / demo-tutor@ / demo-admin@example.com — password: demo-pass-123")
