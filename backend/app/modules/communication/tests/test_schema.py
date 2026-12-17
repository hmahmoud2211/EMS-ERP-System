"""Database rules of announcements (DATABASE_SCHEMA §24, D-111)."""

import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from app.modules.calendar.tests.support import Agenda
from app.modules.communication.models import Announcement
from app.modules.communication.tests.support import ARABIC, ENGLISH
from tests.support.constraints import insert, violated_constraint

NOON = datetime(2027, 3, 4, 10, tzinfo=UTC)


def announcement(of: Agenda, **values: Any) -> Announcement:
    return Announcement(id=uuid.uuid7(), organization_id=of.organization_id, **(ENGLISH | values))


@pytest.mark.parametrize(
    ("values", "constraint"),
    [
        ({"status": "lost", "published_at": NOON}, "status"),
        ({"title_en": None, "body_en": None}, "written"),
        ({"title_en": None} | ARABIC, "english_complete"),
        ({"body_en": None}, "english_complete"),
        ({"title_ar": "خبر"}, "arabic_complete"),
        ({"body_ar": "خبر"}, "arabic_complete"),
        ({"published_at": NOON}, "published_at_matches"),
        ({"status": "withdrawn"}, "published_at_matches"),
        ({"body_en": "x" * 10_001}, "body_length"),
        (ARABIC | {"body_ar": "x" * 10_001}, "body_length"),
    ],
)
async def test_rules(agenda: Agenda, values: dict[str, Any], constraint: str) -> None:
    violated = await violated_constraint(agenda.session, announcement(agenda, **values))
    assert violated == f"ck_announcements_{constraint}"


async def test_it_belongs_to_one_organization(agenda: Agenda, elsewhere: Agenda) -> None:
    theirs = elsewhere.records.department_id
    violated = await violated_constraint(agenda.session, announcement(agenda, department_id=theirs))
    assert violated.startswith("fk_announcements_organization_id")
    await insert(agenda.session, announcement(agenda, department_id=agenda.records.department_id))
