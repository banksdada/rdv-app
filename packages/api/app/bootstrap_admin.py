"""Create the first admin account on a fresh production database.

Run once on the server (Coolify terminal / container exec), with env set:

    BOOTSTRAP_ADMIN_EMAIL=you@rdvtutors.co.uk \\
    BOOTSTRAP_ADMIN_PASSWORD='<choose-a-strong-password>' \\
    python -m app.bootstrap_admin

Idempotent: if the account already exists, nothing changes.
Everyone else (students/parents) self-registers at /register;
extra tutors/admins are created via the admin API (see GO-LIVE.md).
"""

import os

from sqlmodel import Session, select

from .auth import hash_password
from .db import engine, init_db
from .models import User


def bootstrap_admin(session: Session, email: str, password: str, name: str = "Admin") -> tuple[User, bool]:
    email = email.strip().lower()
    existing = session.exec(select(User).where(User.email == email)).first()
    if existing:
        return existing, False
    user = User(email=email, password_hash=hash_password(password), display_name=name, role="admin")
    session.add(user)
    session.commit()
    session.refresh(user)
    return user, True


def main() -> int:
    email = os.environ.get("BOOTSTRAP_ADMIN_EMAIL", "")
    password = os.environ.get("BOOTSTRAP_ADMIN_PASSWORD", "")
    name = os.environ.get("BOOTSTRAP_ADMIN_NAME", "Admin")
    if not email or len(password) < 8:
        print("Set BOOTSTRAP_ADMIN_EMAIL and BOOTSTRAP_ADMIN_PASSWORD (8+ chars) first.")
        return 2
    init_db()
    with Session(engine) as session:
        user, created = bootstrap_admin(session, email, password, name)
    print(f"{'created' if created else 'already exists'}: {user.email} (role={user.role})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
