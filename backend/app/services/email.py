"""Sending email. Add a provider by writing another EmailSender."""

import logging
import smtplib
from email.message import EmailMessage
from typing import Protocol

from app.core.config import Settings

logger = logging.getLogger(__name__)


class EmailSender(Protocol):
    def send(self, *, to: str, subject: str, body: str) -> None: ...


class ConsoleEmailSender:
    """Prints emails in the terminal, for development."""

    def send(self, *, to: str, subject: str, body: str) -> None:
        print(f"\n--- Email to {to} ---\n{subject}\n\n{body}\n---\n", flush=True)


class NoEmailSender:
    """Production without an email service. Never logs the text: it can hold a reset link."""

    def send(self, *, to: str, subject: str, body: str) -> None:
        logger.warning("No email service is set up, so this was not sent: %r", subject)


class SmtpEmailSender:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def send(self, *, to: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"], message["To"], message["Subject"] = self._settings.email_from, to, subject
        message.set_content(body)
        try:
            with smtplib.SMTP(
                self._settings.smtp_host, self._settings.smtp_port, timeout=15
            ) as smtp:
                smtp.starttls()
                if self._settings.smtp_username:
                    smtp.login(
                        self._settings.smtp_username,
                        self._settings.smtp_password.get_secret_value(),
                    )
                smtp.send_message(message)
        except (OSError, smtplib.SMTPException):
            # Runs after the response was sent, so there is nobody left to tell.
            logger.exception("Could not send the email %r", subject)


def build_email_sender(settings: Settings) -> EmailSender:
    if settings.smtp_host:
        return SmtpEmailSender(settings)
    return NoEmailSender() if settings.is_production else ConsoleEmailSender()
