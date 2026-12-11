"""Envoi SMTP d'un mail déjà rédigé, avec des .md convertis en pièces jointes .txt.

Le job choisit le destinataire, le sujet, le corps et les fichiers. Ce module envoie.
"""

import smtplib
import ssl
from email.message import Message
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

import structlog

from sido_bot.config import Settings

log = structlog.get_logger(__name__)


def _txt_filename(path: Path, used: set[str], index: int) -> str:
    if path.name.lower() == "readme.md":
        stem = f"{path.parent.name}-README"
    else:
        stem = path.stem
    filename = f"{stem}.txt"
    if filename in used:
        filename = f"{stem}-{index:02d}.txt"
    used.add(filename)
    return filename


def md_paths_to_txt_attachments(md_paths: list[Path]) -> list[tuple[str, str]]:
    attachments: list[tuple[str, str]] = []
    used: set[str] = set()
    for index, path in enumerate(md_paths, start=1):
        if not path.is_file():
            raise FileNotFoundError(path)
        text = path.read_text(encoding="utf-8")
        attachments.append((text, _txt_filename(path, used, index)))
    return attachments


def build_message(
    settings: Settings,
    to: str,
    subject: str,
    body: str,
    txt_attachments: list[tuple[str, str]],
) -> MIMEMultipart:
    root = MIMEMultipart("mixed")
    root["From"] = settings.email_from
    root["To"] = to
    root["Subject"] = subject
    root.attach(MIMEText(body, "plain", "utf-8"))
    for text, filename in txt_attachments:
        part = MIMEText(text, "plain", "utf-8")
        part.add_header("Content-Disposition", "attachment", filename=filename)
        root.attach(part)
    return root


def send_user_mail(
    settings: Settings,
    to: str,
    subject: str,
    body: str,
    md_paths: list[Path],
) -> None:
    """Envoie un mail. `md_paths` sont les .md déjà choisis ; ils partent en .txt."""
    if not settings.smtp_host or not settings.email_from:
        raise ValueError("SMTP_HOST et EMAIL_FROM doivent être renseignés dans .env")

    txt_attachments = md_paths_to_txt_attachments(md_paths)
    names = [name for _, name in txt_attachments]
    if settings.dry_run:
        log.info(
            "notification.send.dry_run",
            to=to,
            subject=subject,
            attachments=names,
        )
        return

    message = build_message(settings, to, subject, body, txt_attachments)
    host = settings.smtp_host
    port = settings.smtp_port
    log.info(
        "notification.send",
        to=to,
        subject=subject,
        attachments=names,
        host=host,
        port=port,
    )
    context = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=context, timeout=30) as smtp:
            _login_and_send(smtp, settings, message)
    else:
        with smtplib.SMTP(host, port, timeout=30) as smtp:
            smtp.ehlo()
            smtp.starttls(context=context)
            smtp.ehlo()
            _login_and_send(smtp, settings, message)


def _login_and_send(smtp: smtplib.SMTP, settings: Settings, message: Message) -> None:
    user = settings.smtp_user
    password = settings.smtp_password.get_secret_value()
    if user and password:
        smtp.login(user, password)
    smtp.send_message(message)
