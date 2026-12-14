"""Composing and sending transactional email (D-067). Mailpit tests are in the flows that send."""

import logging
from email import message_from_bytes

import pytest
from fastapi import BackgroundTasks

from app.core.config import Settings, SmtpSecurity
from app.shared.services.email import Email, EmailQueue, Mailer, compose

TO = "synthetic.recipient@example.test"
TEMPLATE = "auth.password_reset"
PARAMS = {"name": "Synthetic <b>Name</b>", "minutes": 30}
URL = "emserp://reset-password?token=abc&next=1"


def test_composes_from_the_catalog_in_english() -> None:
    email = compose(TEMPLATE, "en", TO, PARAMS, action_url=URL)
    assert (email.subject, email.action_label) == ("Reset your EMS ERP password", "Reset password")
    assert email.paragraphs[0] == "Hello Synthetic <b>Name</b>,"
    assert len(email.paragraphs) == 3
    assert "30 minutes" in email.paragraphs[1]
    text = email.text()
    # The link follows the greeting, so it is seen first.
    assert text.index(URL) < text.index(email.paragraphs[1])
    assert email.template == TEMPLATE


def test_html_is_escaped_and_right_to_left_in_arabic() -> None:
    english = compose(TEMPLATE, "en", TO, PARAMS, action_url=URL).html()
    assert 'lang="en" dir="ltr"' in english
    assert "<b>Name</b>" not in english
    assert "Synthetic &lt;b&gt;Name&lt;/b&gt;" in english
    assert 'href="emserp://reset-password?token=abc&amp;next=1"' in english

    arabic = compose(TEMPLATE, "ar", TO, PARAMS, action_url=URL)
    assert arabic.subject == "إعادة تعيين كلمة مرور EMS ERP"
    assert 'lang="ar" dir="rtl"' in arabic.html()


def test_an_email_without_a_link_has_no_button() -> None:
    email = compose("users.password_changed", "en", TO, {"name": "Synthetic"})
    assert (email.action_label, email.action_url) == (None, None)
    assert "<a " not in email.html()


def test_builds_a_multipart_message_with_its_language(settings: Settings) -> None:
    email = compose(TEMPLATE, "ar", TO, PARAMS, action_url=URL)
    message = message_from_bytes(Mailer(settings)._message(email).as_bytes())
    assert message["To"] == TO
    assert message["Content-Language"] == "ar"
    assert settings.email_from_address in message["From"]
    assert message.get_content_type() == "multipart/alternative"
    parts = [part.get_content_type() for part in message.walk()][1:]
    assert parts == ["text/plain", "text/html"]


async def test_a_failed_send_is_logged_without_the_address(
    settings: Settings, caplog: pytest.LogCaptureFixture
) -> None:
    closed = settings.model_copy(update={"smtp_port": 9, "smtp_security": SmtpSecurity.NONE})
    background = BackgroundTasks()
    EmailQueue(background, Mailer(closed)).queue(Email(TO, "en", "Subject", ("Body",)))
    with caplog.at_level(logging.ERROR, logger="ems.email"):
        await background()  # Must not raise: the response has already been sent.
    assert [record.getMessage() for record in caplog.records] == ["Email not sent"]
    assert TO not in caplog.text
    assert getattr(caplog.records[0], "error", "") in {"ConnectionRefusedError", "OSError"}
