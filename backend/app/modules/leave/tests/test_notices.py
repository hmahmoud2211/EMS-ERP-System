"""Whom leave tells (D-107), and that a message never says what kind of leave it is. It is a Sunday
in March."""

import uuid
from datetime import date

import pytest

from app.core.i18n import SUPPORTED_LOCALES, translate
from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import Workforce, day
from app.modules.leave.permissions import REQUESTS_MANAGE
from app.modules.leave.tests.desk import ENTRIES, Desk, asking
from app.modules.notifications.tests.support import told_about
from app.shared.registries import ModuleRegistry
from tests.support.access import Caller
from tests.support.jobs import dispatch


async def told(desk: Desk, registry: ModuleRegistry, leave_id: str, kind: str) -> set[uuid.UUID]:
    """Who was told of it, by the module itself rather than by the approval engine."""
    session = desk.workforce.session
    await dispatch(session, registry)
    return {
        each.recipient_user_id
        for each in await told_about(session, uuid.UUID(leave_id))
        if each.type_code == kind
    }


@pytest.fixture
async def manager(workforce: Workforce) -> Person:
    """With a manager of their own, whom nobody tells."""
    return await workforce.person(manager=await workforce.person())


@pytest.fixture
async def managed(desk: Desk, workforce: Workforce, manager: Person) -> Person:
    """Somebody with a manager."""
    person = await workforce.person(manager=manager)
    await workforce.assigned(person, await workforce.week(), date(2026, 1, 4))
    return person


async def test_the_manager_hears_that_approved_leave_is_cancelled(
    desk: Desk, managed: Person, manager: Person, approver: Person, registry: ModuleRegistry
) -> None:
    annual = await desk.annual()
    leave = await desk.approved(managed, approver, asking(annual, 7, 8, reason="Synthetic"))
    cancelled = await desk.act(managed, leave, "cancel", reason="Synthetic")
    assert cancelled.status_code == 200, cancelled.text
    assert await told(desk, registry, leave["id"], "leave.cancelled") == {manager.user_id}
    session = desk.workforce.session
    [notice] = [
        each
        for each in await told_about(session, uuid.UUID(leave["id"]))
        if each.type_code == "leave.cancelled"
    ]
    assert notice.link == f"/leave/requests/{leave['id']}"
    assert set(notice.params) == {"number", "name_en", "name_ar", "starts_on", "ends_on"}
    assert notice.params["starts_on"] == str(day(7))


async def test_when_hr_cancels_the_employee_hears_as_well(
    desk: Desk,
    managed: Person,
    manager: Person,
    approver: Person,
    hr: Caller,
    registry: ModuleRegistry,
) -> None:
    annual = await desk.annual()
    leave = await desk.approved(managed, approver, asking(annual, 7))
    await desk.act(hr, leave, "cancel", reason="Synthetic")
    both = {manager.user_id, managed.user_id}
    assert await told(desk, registry, leave["id"], "leave.cancelled") == both


async def test_a_manager_who_cancels_it_knows(
    desk: Desk, managed: Person, manager: Person, approver: Person, registry: ModuleRegistry
) -> None:
    annual = await desk.annual()
    leave = await desk.approved(managed, approver, asking(annual, 7))
    caller = desk.workforce.caller(manager, "leave.view", REQUESTS_MANAGE)
    done = await desk.act(caller, leave, "cancel", reason="Synthetic")
    assert done.status_code == 200, done.text
    assert await told(desk, registry, leave["id"], "leave.cancelled") == {managed.user_id}


async def test_a_request_withdrawn_before_its_decision_tells_nobody(
    desk: Desk, managed: Person, approver: Person, registry: ModuleRegistry
) -> None:
    annual = await desk.annual()
    leave = await desk.asked(managed, asking(annual, 7))
    await desk.act(managed, leave, "cancel")
    assert await told(desk, registry, leave["id"], "leave.cancelled") == set()


async def test_the_employee_hears_of_leave_entered_for_them(
    desk: Desk, managed: Person, hr: Caller, registry: ModuleRegistry
) -> None:
    annual = await desk.annual()
    body = asking(annual, 0, reason="Synthetic") | {"employee_id": str(managed.employee_id)}
    leave = (await desk.post(ENTRIES, hr, body)).json()
    assert await told(desk, registry, leave["id"], "leave.entered") == {managed.user_id}


async def test_leave_cancelled_at_once_was_never_news(
    desk: Desk, managed: Person, hr: Caller, registry: ModuleRegistry
) -> None:
    """HR entered it for the wrong person, and noticed before the message went out."""
    annual = await desk.annual()
    body = asking(annual, 0, reason="Synthetic") | {"employee_id": str(managed.employee_id)}
    leave = (await desk.post(ENTRIES, hr, body)).json()
    await desk.act(hr, leave, "cancel", reason="Wrong person")
    assert await told(desk, registry, leave["id"], "leave.entered") == set()


@pytest.mark.parametrize("locale", sorted(SUPPORTED_LOCALES))
@pytest.mark.parametrize("kind", ["cancelled", "entered"])
def test_a_preview_names_nobody(locale: str, kind: str) -> None:
    """It shows on a locked phone (D-091)."""
    preview = translate(f"notifications.leave.{kind}.preview", locale)
    assert "{" not in preview
    body = translate(f"notifications.leave.{kind}.body", locale)
    assert "{number}" in body
