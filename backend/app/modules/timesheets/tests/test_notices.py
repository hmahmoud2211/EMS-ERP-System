"""Whom timesheets tell (D-109), and that a message never says why."""

import uuid

from app.core.i18n import SUPPORTED_LOCALES, translate
from app.modules.approvals.tests.support import Person
from app.modules.employees.tests.api import set_status
from app.modules.notifications.models import Notification
from app.modules.notifications.tests.support import told_about
from app.modules.timesheets.tests.support import Office, worked
from app.shared.registries import ModuleRegistry
from tests.support.access import Caller
from tests.support.jobs import dispatch

REOPENED = "timesheets.reopened"


async def told(office: Office, registry: ModuleRegistry, sheet_id: str) -> list[Notification]:
    """What the module itself says of it, rather than the approval engine."""
    session = office.agenda.session
    await dispatch(session, registry)
    notices = await told_about(session, uuid.UUID(sheet_id))
    return [each for each in notices if each.type_code == REOPENED]


async def test_the_employee_hears_that_their_sheet_was_opened_again(
    office: Office,
    person: Person,
    approver: Person,
    hr: Caller,
    activity: uuid.UUID,
    registry: ModuleRegistry,
) -> None:
    sheet = await office.approved(person, approver, worked(activity))
    await office.done(hr, sheet, "reopen", reason="Synthetic reason")
    [notice] = await told(office, registry, sheet["id"])
    assert notice.recipient_user_id == person.user_id
    assert notice.link == f"/timesheets/{sheet['id']}"
    assert notice.params == {"number": sheet["number"], "week": "2027-03-07"}
    for locale in SUPPORTED_LOCALES:
        for part in ("title", "body", "preview"):
            text = translate(f"notifications.{REOPENED}.{part}", locale, notice.params)
            assert "Synthetic" not in text


async def test_one_that_was_sent_again_meanwhile_is_no_news(
    office: Office,
    person: Person,
    approver: Person,
    hr: Caller,
    activity: uuid.UUID,
    registry: ModuleRegistry,
) -> None:
    sheet = await office.approved(person, approver, worked(activity))
    draft = await office.done(hr, sheet, "reopen", reason="Synthetic")
    await office.done(person, draft, "submit")
    assert await told(office, registry, sheet["id"]) == []


async def test_whoever_left_hears_nothing(
    office: Office,
    person: Person,
    approver: Person,
    hr: Caller,
    activity: uuid.UUID,
    registry: ModuleRegistry,
) -> None:
    sheet = await office.approved(person, approver, worked(activity))
    await set_status(office.agenda.session, person.employee_id, "left", left_on=office.now.date())
    await office.done(hr, sheet, "reopen", reason="Synthetic")
    assert await told(office, registry, sheet["id"]) == []
