"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The announcement is for the department that everybody works in. One that is published is what people
read; a draft is what can be changed, published, and deleted.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Final

from app.modules.calendar.tests.support import Agenda
from app.modules.communication.models import Announcement
from app.modules.communication.permissions import PUBLISH, VIEW
from app.modules.communication.tests.support import ANNOUNCEMENTS, ENGLISH, MANAGED
from tests.support.api import Endpoint


@dataclass(frozen=True)
class AnnouncementRecords:
    draft_id: uuid.UUID
    published_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> AnnouncementRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return AnnouncementRecords(uuid.uuid7(), uuid.uuid7())


async def announcement_records(agenda: Agenda) -> AnnouncementRecords:
    keys: dict[str, Any] = {
        "organization_id": agenda.organization_id,
        "department_id": agenda.records.department_id,
    }
    draft = Announcement(id=uuid.uuid7(), **keys, **ENGLISH)
    published = Announcement(
        id=uuid.uuid7(),
        status="published",
        published_at=datetime(2027, 3, 1, 10, tzinfo=UTC),
        **keys,
        **ENGLISH,
    )
    records = AnnouncementRecords(draft.id, published.id)
    agenda.session.add_all([draft, published])
    await agenda.session.commit()
    return records


type AnnouncementEndpoint = Endpoint[AnnouncementRecords]


def _written(_: AnnouncementRecords) -> dict[str, Any]:
    return dict(ENGLISH)


def _unchanged(_: AnnouncementRecords) -> dict[str, Any]:
    return {"version": 1}


_ITEM = f"{ANNOUNCEMENTS}/{{id}}"

ENDPOINTS: Final[list[AnnouncementEndpoint]] = [
    Endpoint("GET", ANNOUNCEMENTS, VIEW, "published"),
    Endpoint("GET", _ITEM, VIEW, "published"),
    Endpoint("GET", MANAGED, PUBLISH, "draft"),
    Endpoint("POST", ANNOUNCEMENTS, PUBLISH, "draft", _written),
    Endpoint("PATCH", _ITEM, PUBLISH, "draft", _unchanged),
    Endpoint("DELETE", _ITEM, PUBLISH, "draft"),
    Endpoint("POST", f"{_ITEM}/actions/publish", PUBLISH, "draft", _unchanged),
    Endpoint("POST", f"{_ITEM}/actions/withdraw", PUBLISH, "published", _unchanged),
]
