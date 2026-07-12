from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)


def send_otp_email(to_email: str, otp_code: str) -> None:
    settings = get_settings()

    if not settings.SMTP_HOST:
        logger.warning(
            "smtp_not_configured",
            extra={"detail": "SMTP_HOST is not set. OTP email was not sent.", "to_email": to_email},
        )
        return

    message = EmailMessage()
    message["Subject"] = "Your verification code"
    message["From"] = settings.SMTP_FROM or settings.SMTP_USER
    message["To"] = to_email
    message.set_content(
        "\n".join(
            [
                "Your verification code is:",
                "",
                otp_code,
                "",
                "This code expires in 10 minutes.",
                "",
                "If you did not request this code, you can ignore this email.",
            ]
        )
    )

    try:
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=30) as smtp:
            smtp.starttls()
            if settings.SMTP_USER:
                smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.send_message(message)
        logger.info("otp_email_sent", extra={"to_email": to_email})
    except Exception:
        logger.exception("otp_email_send_failed", extra={"to_email": to_email})
