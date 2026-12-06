import asyncio
import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.settings import settings

logger = logging.getLogger(__name__)

_TEMPLATES = {
    "en": (
        "Your Shyrsha confirmation code",
        "Your code to confirm your email: {code}\n\nIt is valid for {minutes} minutes. "
        "If you didn't sign up for Shyrsha, ignore this email.",
    ),
    "ru": (
        "Код подтверждения Shyrsha",
        "Ваш код для подтверждения почты: {code}\n\nОн действует {minutes} минут. "
        "Если вы не регистрировались в Shyrsha, просто проигнорируйте это письмо.",
    ),
    "kk": (
        "Shyrsha растау коды",
        "Поштаңызды растау коды: {code}\n\nКод {minutes} минут жарамды. "
        "Егер сіз Shyrsha-да тіркелмесеңіз, бұл хатты елемеңіз.",
    ),
}


class EmailSendError(Exception):
    pass


def _send_smtp(message: EmailMessage) -> None:
    context = ssl.create_default_context()
    if settings.SMTP_SECURITY == "ssl":
        server: smtplib.SMTP = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20, context=context)
    else:
        server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=20)
    with server:
        if settings.SMTP_SECURITY == "starttls":
            server.starttls(context=context)
        if settings.SMTP_USERNAME:
            server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        server.send_message(message)


async def send_verification_code(email: str, code: str, language: str) -> None:
    subject, body = _TEMPLATES.get(language, _TEMPLATES["en"])
    body = body.format(code=code, minutes=settings.EMAIL_CODE_TTL_MINUTES)

    if settings.EMAIL_BACKEND == "console":
        logger.warning("[console email] to=%s subject=%r code=%s", email, subject, code)
        return

    message = EmailMessage()
    message["From"] = settings.SMTP_FROM
    message["To"] = email
    message["Subject"] = subject
    message.set_content(body)
    try:
        await asyncio.to_thread(_send_smtp, message)
    except (smtplib.SMTPException, OSError) as exc:
        logger.error("Sending email to %s failed: %s", email, exc)
        raise EmailSendError from exc


def _main() -> None:
    import sys

    if len(sys.argv) != 2:
        print("usage: python -m app.infrastructure.mailer <to-address>")
        raise SystemExit(2)
    if settings.EMAIL_BACKEND != "smtp":
        print("EMAIL_BACKEND is not 'smtp' in API/.env: nothing would be sent.")
        raise SystemExit(1)
    message = EmailMessage()
    message["From"] = settings.SMTP_FROM
    message["To"] = sys.argv[1]
    message["Subject"] = "Shyrsha: test email"
    message.set_content("If you can read this, Shyrsha can send confirmation codes.")
    print(f"Sending via {settings.SMTP_HOST}:{settings.SMTP_PORT} ({settings.SMTP_SECURITY}) as {settings.SMTP_USERNAME}...")
    try:
        _send_smtp(message)
    except smtplib.SMTPAuthenticationError as exc:
        print(f"Login refused ({exc.smtp_code}). For Gmail use an app password, not your normal password:")
        print("  https://myaccount.google.com/apppasswords (needs 2-step verification turned on)")
        raise SystemExit(1)
    except (smtplib.SMTPException, OSError) as exc:
        print(f"Sending failed: {type(exc).__name__}: {exc}")
        raise SystemExit(1)
    print("Sent. Check the inbox (and the Spam folder).")


if __name__ == "__main__":
    _main()
