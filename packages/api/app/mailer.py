"""Outbound mail (global_test.md item 7).

Slice 1 sends no email. This module is the single send path for later slices
(lesson reminders): SMTP via env config, plus a suppression list so bounced
or complained addresses are never mailed again.
"""

import smtplib
from email.message import EmailMessage

from sqlmodel import Session

from .config import settings
from .models import SuppressedEmail


class MailNotConfigured(Exception):
    pass


class SuppressedAddress(Exception):
    pass


def is_suppressed(session: Session, email: str) -> bool:
    return session.get(SuppressedEmail, email.lower()) is not None


def suppress(session: Session, email: str, reason: str = "bounced") -> None:
    key = email.lower()
    if session.get(SuppressedEmail, key) is None:
        session.add(SuppressedEmail(email=key, reason=reason))
        session.commit()


def send_email(session: Session, to: str, subject: str, body: str) -> None:
    if is_suppressed(session, to):
        raise SuppressedAddress(to)
    if not settings.smtp_host:
        raise MailNotConfigured("SMTP_HOST is not set")
    msg = EmailMessage()
    msg["From"] = settings.smtp_from
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
        if settings.smtp_tls:
            smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(msg)
