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
    if settings.smtp_user and not settings.smtp_password:
        raise MailNotConfigured("SMTP_USER is set but SMTP_PASSWORD is empty")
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


def describe_smtp_error(exc: Exception) -> str:
    """Turn raw smtplib errors into the likely cause + fix (for mailtest/admin log)."""
    text = str(exc)
    code = ""
    if isinstance(exc, smtplib.SMTPRecipientsRefused):
        first = next(iter(exc.recipients.values()), (None, b"")) if exc.recipients else (None, b"")
        code = str(first[0] or "")
        text = f"{code} {first[1].decode(errors='replace') if isinstance(first[1], bytes) else first[1]}"
    elif isinstance(exc, smtplib.SMTPResponseException):
        code = str(exc.smtp_code)
        text = f"{code} {exc.smtp_error.decode(errors='replace') if isinstance(exc.smtp_error, bytes) else exc.smtp_error}"
    if code == "530" or "Authentication required" in text:
        return ("530 Authentication required — the mail server wants a login, but none was presented. "
                "Set SMTP_USER and SMTP_PASSWORD in Coolify (for Gmail: SMTP_USER=your Gmail address and "
                "SMTP_PASSWORD=a Google App Password, not your account password), then redeploy/restart the api service.")
    if code == "535" or "authentication failed" in text.lower() or "bad credentials" in text.lower():
        return ("535 authentication failed — SMTP_USER/SMTP_PASSWORD were rejected. For Gmail, generate an "
                "App Password (Google Account → Security → App passwords; needs 2-Step Verification) and use that as "
                "SMTP_PASSWORD. Also check SMTP_FROM matches SMTP_USER.")
    if code in ("550", "553") or "relay" in text.lower() or "sender" in text.lower():
        return ("Server refused the sender/recipient. Check SMTP_FROM is an address your mail provider allows "
                "(for Gmail it must be the same account as SMTP_USER) and that the recipient exists.")
    if isinstance(exc, (ConnectionRefusedError, TimeoutError, OSError)):
        return ("Could not connect to the mail server. Check SMTP_HOST/SMTP_PORT (587=STARTTLS, 465=SSL) "
                "and that the host is reachable from the server.")
    return f"Mail server error: {text}"
