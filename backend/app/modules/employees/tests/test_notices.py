"""Whom the reminders tell, and what (D-091, D-101)."""

import string
import uuid
from datetime import date, timedelta
from typing import Any, Final

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.i18n import SUPPORTED_LOCALES, has_message, translate
from app.main import build_registry
from app.modules.access.tests.factories import RoleFactory, assign
from app.modules.documents.tests.support import MODULES
from app.modules.employees.events import (
    CERTIFICATION_EXPIRING,
    CONTRACT_ENDING,
    PROBATION_ENDING,
    LastDayNear,
)
from app.modules.employees.models import Certification, Employee, EmploymentContract
from app.modules.employees.permissions import CONTRACTS_MANAGE, CONTRACTS_VIEW, UPDATE, VIEW
from app.modules.employees.services.reminders import remind_of_last_days
from app.modules.employees.tests.api import linked, set_status
from app.modules.employees.tests.factories import EmployeeFactory
from app.modules.employees.tests.profiles import ProfileRecords
from app.modules.notifications.tests.support import told_about
from app.shared.registries import ModuleRegistry
from app.shared.services.jobs import JobContext
from app.shared.services.notification_types import NotificationMessage
from app.shared.services.scope import DataScope
from tests.support.access import Caller
from tests.support.events import event_of
from tests.support.jobs import dispatch, job_sessions

TODAY = date(2026, 12, 16)
CONTRACT, PROBATION = "employees.contract_ending", "employees.probation_ending"
FOR_HR, FOR_ITS_HOLDER = (
    "employees.certification_expiring",
    "employees.own_certification_expiring",
)
EVENTS: Final = {
    CONTRACT: CONTRACT_ENDING,
    PROBATION: PROBATION_ENDING,
    FOR_HR: CERTIFICATION_EXPIRING,
    FOR_ITS_HOLDER: CERTIFICATION_EXPIRING,
}
NAMES = {"name_en": "Synthetic Nour", "name_ar": "نور التجريبي"}


@pytest.fixture
def registry() -> ModuleRegistry:
    return build_registry(MODULES)


class Office:
    """An organization with the colleague, whose contract, probation, and certificate end today."""

    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, records: ProfileRecords
    ) -> None:
        self.session = session
        self.registry = registry
        self.records = records

    async def holder_of(self, *permissions: str, employee_id: uuid.UUID | None = None) -> Caller:
        """Another employee, unless one is named, with a role that grants these."""
        organization_id = self.records.organization_id
        if employee_id is None:
            code = f"SYN-{uuid.uuid4().hex[:8].upper()}"
            employee = await EmployeeFactory().placed_in(
                self.session, self.records, employee_code=code
            )
            employee_id = employee.id
        person = await linked(self.session, employee_id, organization_id)
        granted = dict.fromkeys(permissions, DataScope.ORGANIZATION)
        role = await RoleFactory().custom(
            self.session, organization_id, granted, code=f"synthetic_{uuid.uuid4().hex}"
        )
        await assign(self.session, person.user_id, role.id, organization_id)
        await self.session.commit()
        return person

    async def change(self, model: Any, record_id: uuid.UUID, **values: Any) -> None:
        await self.session.execute(update(model).where(model.id == record_id).values(**values))
        await self.session.commit()

    async def says(self, code: str, **payload: Any) -> NotificationMessage | None:
        """What the type says of the colleague's record that ends today."""
        contract = code in {CONTRACT, PROBATION}
        values: dict[str, Any] = {
            "record_id": self.records.contract_id if contract else self.records.certification_id,
            "employee_id": self.records.colleague_id,
            "last_day": TODAY,
        }
        event = event_of(
            EVENTS[code],
            LastDayNear(**(values | payload)),
            organization_id=self.records.organization_id,
        )
        return await self.registry.notifications.types[code].describe(self.session, event)

    def link_of(self, code: str, message: NotificationMessage) -> str | None:
        return self.registry.notifications.types[code].link_for(message)


@pytest.fixture
async def office(
    db_session: AsyncSession, registry: ModuleRegistry, profile_a: ProfileRecords
) -> Office:
    office = Office(db_session, registry, profile_a)
    await office.change(
        Employee,
        profile_a.colleague_id,
        full_name_en=NAMES["name_en"],
        full_name_ar=NAMES["name_ar"],
    )
    ends = {"ends_on": TODAY, "probation_ends_on": TODAY}
    await office.change(EmploymentContract, profile_a.contract_id, **ends)
    certificate = {"name": "Synthetic Permit", "expires_on": TODAY}
    await office.change(Certification, profile_a.certification_id, **certificate)
    return office


@pytest.mark.parametrize("code", [CONTRACT, PROBATION])
async def test_whoever_manages_contracts_hears_of_the_end_of_one(office: Office, code: str) -> None:
    """Not the employee, and not whoever only reads contracts or keeps the records."""
    await linked(office.session, office.records.colleague_id, office.records.organization_id)
    manager = await office.holder_of(CONTRACTS_MANAGE)
    await office.holder_of(CONTRACTS_VIEW, VIEW, UPDATE)
    message = await office.says(code)
    assert message is not None
    assert message.recipient_user_ids == {manager.user_id}
    assert message.params == NAMES | {"date": "2026-12-16"}
    colleague_id = office.records.colleague_id
    assert (message.entity_type, message.entity_id) == ("employees.employee", colleague_id)
    assert office.link_of(code, message) == f"/directory/{colleague_id}/contracts"


async def test_a_certificate_is_its_holders_and_the_record_keepers(office: Office) -> None:
    keeper = await office.holder_of(UPDATE)
    await office.holder_of(VIEW, CONTRACTS_MANAGE)
    params = NAMES | {"date": "2026-12-16", "certificate": "Synthetic Permit"}
    message = await office.says(FOR_HR)
    assert message is not None
    assert message.recipient_user_ids == {keeper.user_id}
    assert message.params == params
    career = f"/directory/{office.records.colleague_id}/career"
    assert office.link_of(FOR_HR, message) == career
    assert await office.says(FOR_ITS_HOLDER) is None  # They have no account yet.

    organization_id = office.records.organization_id
    holder = await linked(office.session, office.records.colleague_id, organization_id)
    message = await office.says(FOR_ITS_HOLDER)
    assert message is not None
    assert message.recipient_user_ids == {holder.user_id}
    assert message.params == params
    # Their own profile, which they may open without a permission.
    assert office.link_of(FOR_ITS_HOLDER, message) == "/profile/employment/career"


async def test_a_record_keeper_hears_of_their_own_certificate_once(office: Office) -> None:
    keeper = await office.holder_of(UPDATE, employee_id=office.records.colleague_id)
    for_hr, for_its_holder = await office.says(FOR_HR), await office.says(FOR_ITS_HOLDER)
    assert for_hr is not None
    assert for_its_holder is not None
    assert for_hr.recipient_user_ids == frozenset()
    assert for_its_holder.recipient_user_ids == {keeper.user_id}


async def test_a_name_in_one_language_stands_in_for_the_other(office: Office) -> None:
    await office.change(Employee, office.records.colleague_id, full_name_ar=None)
    message = await office.says(CONTRACT)
    assert message is not None
    assert message.params["name_ar"] == NAMES["name_en"]


class TestOutOfDate:
    """What was decided between the reminder and its dispatch tells nobody."""

    @pytest.mark.parametrize("code", list(EVENTS))
    async def test_another_day_or_no_record(self, office: Office, code: str) -> None:
        person = await office.holder_of(
            CONTRACTS_MANAGE, UPDATE, employee_id=office.records.colleague_id
        )
        assert person is not None
        assert await office.says(code) is not None
        assert await office.says(code, last_day=TODAY + timedelta(days=1)) is None
        assert await office.says(code, record_id=uuid.uuid7()) is None

    @pytest.mark.parametrize("code", list(EVENTS))
    async def test_somebody_who_has_left(self, office: Office, code: str) -> None:
        await office.holder_of(CONTRACTS_MANAGE, UPDATE, employee_id=office.records.colleague_id)
        await set_status(office.session, office.records.colleague_id, "left", left_on=TODAY)
        assert await office.says(code) is None

    @pytest.mark.parametrize("code", [CONTRACT, PROBATION])
    async def test_a_contract_ended_early(self, office: Office, code: str) -> None:
        await office.change(EmploymentContract, office.records.contract_id, ended_on=TODAY)
        assert await office.says(code) is None


async def test_a_reminder_reaches_the_notifications(office: Office, settings: Settings) -> None:
    """From the job, through the outbox, to the app."""
    hr = await office.holder_of(CONTRACTS_MANAGE, UPDATE)
    organization_id = office.records.organization_id
    holder = await linked(office.session, office.records.colleague_id, organization_id)
    jobs = JobContext(job_sessions(office.session), office.registry, settings)
    assert await remind_of_last_days(jobs, TODAY) == 3
    await dispatch(office.session, office.registry)
    told = await told_about(office.session, office.records.colleague_id)
    assert {(each.type_code, each.recipient_user_id) for each in told} == {
        (CONTRACT, hr.user_id),
        (PROBATION, hr.user_id),
        (FOR_HR, hr.user_id),
        (FOR_ITS_HOLDER, holder.user_id),
    }


@pytest.mark.parametrize("locale", sorted(SUPPORTED_LOCALES))
def test_every_type_has_its_texts_and_the_preview_names_nothing(
    registry: ModuleRegistry, locale: str
) -> None:
    own = {k.code: k for k in registry.notifications.types.values() if k.module_id == "employees"}
    assert own.keys() == EVENTS.keys()
    name = f"name_{locale}"
    expected = {
        CONTRACT: {name, "date"},
        PROBATION: {name, "date"},
        FOR_HR: {name, "date", "certificate"},
        FOR_ITS_HOLDER: {"date", "certificate"},
    }
    for code, kind in own.items():
        for part in ("title", "body", "preview"):
            assert has_message(kind.text_key(part), locale), kind.text_key(part)
        assert _placeholders(translate(kind.text_key("body"), locale)) == expected[code]
        # Email and push carry the preview (requirements §22).
        assert _placeholders(translate(kind.text_key("preview"), locale)) == set()


def _placeholders(text: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(text) if name}
