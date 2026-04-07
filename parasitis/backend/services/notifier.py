"""
Notifications email SMTP.
"""

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from backend.config import settings

logger = logging.getLogger("chef.services.notifier")


def send_notification(subject: str, body: str) -> None:
    """Envoie un email de notification. Non-bloquant : log en warning si echec."""
    recipients = [r.strip() for r in settings.NOTIFY_RECIPIENTS.split(",") if r.strip()]
    if not recipients:
        logger.warning("Aucun destinataire configure (NOTIFY_RECIPIENTS)")
        return

    msg = MIMEMultipart()
    msg["From"] = settings.SMTP_USER
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.attach(MIMEText(body, "plain", "utf-8"))

    try:
        with smtplib.SMTP(settings.SMTP_SERVER, settings.SMTP_PORT, timeout=15) as smtp:
            smtp.starttls()
            smtp.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            smtp.sendmail(settings.SMTP_USER, recipients, msg.as_string())
        logger.info("Email envoye: '%s' -> %s", subject, recipients)
    except Exception as e:
        logger.warning("Email non envoye (non-bloquant): %s", e)


def send_success(item_name: str, item_id: str, dropbox_url: str = "") -> None:
    subject = f"[Parasitis] Workflow termine - {item_name}"
    body = (
        f"Le workflow pour '{item_name}' (ID: {item_id}) a ete complete avec succes.\n"
    )
    if dropbox_url:
        body += f"\nPDF signe disponible : {dropbox_url}\n"
    send_notification(subject, body)


def send_error(item_name: str, item_id: str, step: str, error: str) -> None:
    subject = f"[Parasitis] ERREUR - {item_name}"
    body = (
        f"Erreur lors du workflow pour '{item_name}' (ID: {item_id}).\n"
        f"Etape : {step}\n"
        f"Erreur : {error}\n"
    )
    send_notification(subject, body)
