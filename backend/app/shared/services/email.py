"""Transactional email: composing AR/EN messages and sending them over SMTP (D-067).

- Templates live in the module catalogs, under `emails.<module>.<name>`: `subject`, `body`
  (paragraphs separated by blank lines), and an optional `action` label for the link button.
- Emails are queued on the request's background tasks. They are sent after the response, so
  sending time never shows in it, and only when the request succeeded. A request with an
  `Idempotency-Key` sends them once its transaction has committed (D-087).
- Messages carry no sensitive data apart from a link (SECURITY §3.6). Failures are logged without
  the recipient's address.

Account emails stay on background tasks: their links carry one-time tokens, which must never be
stored, not even in the outbox (D-091). The `notifications` module's emails carry no token; its
delivery job sends them through the same `Mailer`. Development and tests send to Mailpit.
"""

import asyncio
import html
import logging
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr, make_msgid
from functools import partial
from typing import Annotated, Any

from fastapi import BackgroundTasks, Depends, Request

from app.core.config import Settings, SmtpSecurity
from app.core.i18n import has_message, translate
from app.core.idempotency import IdempotencyContext, idempotency_context
from app.core.resources import Resources

logger = logging.getLogger("ems.email")

_RTL_LOCALES = frozenset({"ar"})


@dataclass(frozen=True)
class Email:
    to: str
    locale: str
    subject: str
    paragraphs: tuple[str, ...]
    action_label: str | None = None
    action_url: str | None = None
    template: str = ""

    def text(self) -> str:
        parts = list(self.paragraphs)
        if self.action_url is not None:
            parts.insert(1, f"{self.action_label or ''}\n{self.action_url}".strip())
        return "\n\n".join(parts) + "\n"

    def html(self) -> str:
        direction = "rtl" if self.locale in _RTL_LOCALES else "ltr"
        blocks = [f"<p>{html.escape(paragraph)}</p>" for paragraph in self.paragraphs]
        if self.action_url is not None:
            url, label = html.escape(self.action_url), html.escape(self.action_label or "")
            blocks.insert(1, f'<p><a href="{url}">{label or url}</a></p>')
        body = "\n".join(blocks)
        return (
            f'<!DOCTYPE html><html lang="{self.locale}" dir="{direction}"><body>\n'
            f"{body}\n</body></html>\n"
        )


def compose(
    template: str,
    locale: str,
    to: str,
    params: dict[str, Any],
    action_url: str | None = None,
) -> Email:
    """Builds an email from `emails.<template>` in the recipient's language."""
    key = f"emails.{template}"
    body = translate(f"{key}.body", locale, params)
    action = translate(f"{key}.action", locale, params) if has_message(f"{key}.action") else None
    return Email(
        to=to,
        locale=locale,
        subject=translate(f"{key}.subject", locale, params),
        paragraphs=tuple(p.strip() for p in body.split("\n\n") if p.strip()),
        action_label=action,
        action_url=action_url,
        template=template,
    )


class Mailer:
    """Sends over SMTP in a worker thread, so the event loop never waits for the server."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def send(self, email: Email) -> None:
        await asyncio.to_thread(self._send, self._message(email))

    def _message(self, email: Email) -> EmailMessage:
        settings = self.settings
        message = EmailMessage()
        message["From"] = formataddr((settings.email_from_name, settings.email_from_address))
        message["To"] = email.to
        message["Subject"] = email.subject
        message["Message-ID"] = make_msgid(domain=settings.email_from_address.split("@")[-1])
        message.set_content(email.text())
        message.add_alternative(email.html(), subtype="html")
        # After the body: making the message multipart moves Content-* headers to the parts.
        message["Content-Language"] = email.locale
        return message

    def _send(self, message: EmailMessage) -> None:
        settings = self.settings
        timeout = settings.smtp_timeout_seconds
        context = ssl.create_default_context()
        client: smtplib.SMTP
        if settings.smtp_security is SmtpSecurity.TLS:
            client = smtplib.SMTP_SSL(
                settings.smtp_host, settings.smtp_port, timeout=timeout, context=context
            )
        else:
            client = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=timeout)
        with client:
            if settings.smtp_security is SmtpSecurity.STARTTLS:
                client.starttls(context=context)
            if settings.smtp_username and settings.smtp_password is not None:
                client.login(settings.smtp_username, settings.smtp_password.get_secret_value())
            client.send_message(message)


async def _send_quietly(mailer: Mailer, email: Email) -> None:
    try:
        await mailer.send(email)
    except (OSError, smtplib.SMTPException) as error:
        # The address is personal data, so only the template and the error are logged.
        logger.error(  # The traceback would repeat the server's reply.
            "Email not sent", extra={"template": email.template, "error": type(error).__name__}
        )


class EmailQueue:
    """Emails to send once the request has succeeded."""

    def __init__(
        self,
        background: BackgroundTasks,
        mailer: Mailer,
        idempotency: IdempotencyContext | None = None,
    ) -> None:
        self.background = background
        self.mailer = mailer
        self.idempotency = idempotency

    def queue(self, email: Email) -> None:
        self.background.add_task(self._release, email)

    async def _release(self, email: Email) -> None:
        # Background tasks run once the route's response has gone out. A keyed request's response
        # goes to its middleware first, before the commit, so the email waits for the commit.
        if self.idempotency is None:
            await _send_quietly(self.mailer, email)
        else:
            self.idempotency.after_commit.append(partial(_send_quietly, self.mailer, email))


def _email_queue(request: Request, background: BackgroundTasks, resources: Resources) -> EmailQueue:
    return EmailQueue(background, Mailer(resources.settings), idempotency_context(request))


# FastAPI dependency: queue an email for after the response.
Emails = Annotated[EmailQueue, Depends(_email_queue)]
