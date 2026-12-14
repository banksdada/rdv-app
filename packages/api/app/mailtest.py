"""Send one test email: python -m app.mailtest you@example.com"""

import sys

from sqlmodel import Session

from .db import engine, init_db
from .mailer import MailNotConfigured, SuppressedAddress, describe_smtp_error, send_email


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: python -m app.mailtest you@example.com")
        return 2
    init_db()
    with Session(engine) as session:
        try:
            send_email(
                session,
                sys.argv[1],
                "RDV Tutors — mail test",
                "This is a test email from the RDV Tutors API. SPF/DKIM/DMARC check in progress.",
            )
        except MailNotConfigured as exc:
            print(f"mail not configured: {exc}")
            return 1
        except SuppressedAddress:
            print(f"{sys.argv[1]} is on the suppression list and was not emailed")
            return 1
        except Exception as exc:
            print(describe_smtp_error(exc))
            return 1
    print(f"sent to {sys.argv[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
