"""Reading the emails Mailpit caught, for end-to-end email tests (TESTING.md).

Mailpit is part of the Docker Compose stack and of CI. The API URL is `MAILPIT_API_URL`, by
default the local one. Every test account has a unique address, so a search by recipient finds
only that test's emails.
"""

import asyncio
import os
import re
from dataclasses import dataclass
from typing import Final
from urllib.parse import parse_qs, urlsplit

import httpx

MAILPIT_API_URL: Final = os.environ.get("MAILPIT_API_URL", "http://localhost:8025")
_LINK = re.compile(r"emserp://\S+")
_POLL_SECONDS: Final = 0.1
_POLL_ATTEMPTS: Final = 30


@dataclass(frozen=True)
class CaughtEmail:
    subject: str
    to: tuple[str, ...]
    sender: str
    text: str
    html: str
    language: str | None

    def link(self) -> str:
        """The app link in the email: there is at most one."""
        links = _LINK.findall(self.text)
        assert len(links) == 1, self.text
        return str(links[0])

    def token(self) -> str:
        return parse_qs(urlsplit(self.link()).query)["token"][0]


async def _caught(client: httpx.AsyncClient, message_id: str) -> CaughtEmail:
    message = (await client.get(f"/api/v1/message/{message_id}")).raise_for_status().json()
    headers = (await client.get(f"/api/v1/message/{message_id}/headers")).raise_for_status()
    language = headers.json().get("Content-Language", [None])[0]
    return CaughtEmail(
        subject=message["Subject"],
        to=tuple(recipient["Address"] for recipient in message["To"]),
        sender=message["From"]["Address"],
        text=message["Text"],
        html=message["HTML"],
        language=language,
    )


async def emails_to(address: str, expected: int = 1) -> list[CaughtEmail]:
    """The emails sent to `address`, newest first, once at least `expected` have arrived.

    With `expected=0` it returns at once: use it to check that nothing was sent, after the
    request has finished (its background tasks run before the test client returns).
    """
    async with httpx.AsyncClient(base_url=MAILPIT_API_URL, timeout=5) as client:
        for _ in range(_POLL_ATTEMPTS):
            search = await client.get("/api/v1/search", params={"query": f'to:"{address}"'})
            summaries = search.raise_for_status().json()["messages"]
            if len(summaries) >= expected:
                return [await _caught(client, summary["ID"]) for summary in summaries]
            await asyncio.sleep(_POLL_SECONDS)
    msg = f"Expected {expected} email(s), Mailpit has {len(summaries)}"
    raise AssertionError(msg)


async def only_email_to(address: str) -> CaughtEmail:
    emails = await emails_to(address)
    assert len(emails) == 1, [email.subject for email in emails]
    return emails[0]
