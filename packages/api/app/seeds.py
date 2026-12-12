"""Deterministic seed data — identical on every run, no randomness.

Real catalogue rows are imported separately (see COOLIFY.md); these demo rows
mirror the shop categories so the storefront renders end to end today.
"""

from sqlmodel import Session, select

from .models import Product

SEED_PRODUCTS: list[dict] = [
    {"name": "GCSE Maths Revision Guide", "category": "Revision guide", "subject": "Maths", "level": "GCSE", "price_pence": 1499, "sort_order": 1, "description": "Examiner-written revision guide covering the full GCSE Maths spec."},
    {"name": "GCSE English Literature Workbook", "category": "Workbook", "subject": "English", "level": "GCSE", "price_pence": 1299, "sort_order": 2, "description": "Practice tasks and model answers for GCSE English Literature."},
    {"name": "Combined Science Mock Exam Pack", "category": "Mock exam", "subject": "Combined Science", "level": "GCSE", "price_pence": 999, "sort_order": 3, "description": "Timed mock papers with mark schemes, written by GCSE examiners."},
    {"name": "A-Level Biology Past Paper Pack", "category": "Past paper pack", "subject": "Biology", "level": "A-Level", "price_pence": 1799, "sort_order": 4, "description": "Selected past papers with examiner mark schemes."},
    {"name": "11+ Lesson Bundle (4 sessions)", "category": "Lesson bundle", "subject": "Maths", "level": "11+", "price_pence": 12000, "sort_order": 5, "description": "Four one-to-one online lessons preparing for the 11+."},
]


def seed_products(session: Session) -> int:
    """Insert seed products that are not already present (matched on name)."""
    existing = set(session.exec(select(Product.name)).all())
    added = 0
    for row in SEED_PRODUCTS:
        if row["name"] in existing:
            continue
        session.add(Product(**row, is_seed=True))
        added += 1
    session.commit()
    return added


if __name__ == "__main__":
    from .db import engine

    with Session(engine) as session:
        print(f"seeded {seed_products(session)} products")
