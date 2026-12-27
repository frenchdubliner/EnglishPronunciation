import logging
import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger("uvicorn.error")  # shown by uvicorn without extra configuration


def send_mail(to: str, subject: str, body: str) -> None:
    """Send a plain-text email. Slow, so call it from a background task.

    Failures are logged, not raised: by then the response has already been sent.
    """
    settings = get_settings()
    if not settings.mail_enabled:
        logger.warning("SMTP is not configured. Email to %s: %s\n%s", to, subject, body)
        return

    assert settings.smtp_username and settings.smtp_password
    message = EmailMessage()
    message["From"] = settings.mail_from or settings.smtp_username
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)

    context = ssl.create_default_context()
    try:
        if settings.smtp_port == 465:  # TLS from the start
            smtp = smtplib.SMTP_SSL(settings.smtp_host, 465, timeout=20, context=context)
        else:
            smtp = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20)
        with smtp:
            if settings.smtp_port != 465:
                smtp.starttls(context=context)
            smtp.login(settings.smtp_username, settings.smtp_password.get_secret_value())
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.exception("Could not send email %r", subject)
