"""Workflow D, part 1 (BUSINESS_WORKFLOWS §5, D1 and D2): from joining to what payroll will read.

Everybody acts over the API, as the people would. HR takes somebody on once, and gives them an
account and a schedule. The newcomer checks in and out, asks for leave and overtime, and sends their
week. Their direct manager decides all of it. The week begins on Sunday 2027-03-07, in Cairo, and
the clock is the test's. Everything is synthetic.
"""

import uuid
from collections import Counter
from collections.abc import AsyncIterator
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Final

import httpx
import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.modules import INSTALLED_MODULES
from app.modules.access.tests.factories import AccessFactories
from app.modules.approvals.enums import ActionType
from app.modules.approvals.models import WorkflowAction
from app.modules.approvals.tests.requests import request_type
from app.modules.approvals.tests.support import Person, Staff, published_workflow, step
from app.modules.attendance.models import OVERTIME
from app.modules.attendance.routers.common import current_time as attendance_time
from app.modules.attendance.services.closing import close_days
from app.modules.attendance.tests.support import SCHEDULE_ASSIGNMENTS, Workforce, at, day
from app.modules.attendance.tests.timeclock import OVERTIME_REQUESTS, REPORT, Timeclock
from app.modules.employees.tests.profiles import CONTACT, PERSONAL, EmploymentTypeFactory
from app.modules.leave.models import LEAVE_REQUEST
from app.modules.leave.routers.common import current_time as leave_time
from app.modules.leave.tests import desk as leave_support
from app.modules.leave.tests.desk import Desk, asking
from app.modules.timesheets.models import TIMESHEET
from app.modules.timesheets.routers.common import current_time as timesheet_time
from app.modules.timesheets.tests import support as timesheet_support
from app.modules.timesheets.tests.support import SHEETS, Office, worked
from app.shared.registries import ModuleRegistry, get_registry
from app.shared.services.jobs import JobContext
from tests.support.access import Caller, GrantTable
from tests.support.http import app_of, module_client
from tests.support.jobs import job_sessions

# Callers sign in by a header (D-057).
MODULES: Final = tuple(each for each in INSTALLED_MODULES if each != "auth")
EMPLOYEES: Final = "/api/v1/employees"
ONBOARDINGS: Final = "/api/v1/employee-onboardings"
HR_PERMISSIONS: Final = (
    *("employees.view", "employees.create", "employees.update"),
    *("employees.contracts.view", "employees.contracts.manage"),
    *("employees.personal_details.view", "employees.personal_details.manage"),
    *("attendance.view", "attendance.schedules.manage", "leave.view", "timesheets.view"),
)


def _switched_on(registry: ModuleRegistry) -> None:
    leave_support.switched_on(registry)
    timesheet_support.switched_on(registry)


@dataclass
class Company:
    """One organization, with the three modules' test support on the same clock."""

    client: httpx.AsyncClient
    workforce: Workforce
    clock: Timeclock
    desk: Desk
    office: Office
    hr: Caller
    manager: Person

    @property
    def session(self) -> AsyncSession:
        return self.workforce.session

    async def send(self, method: str, url: str, body: dict[str, Any] | None = None) -> Any:
        """As HR."""
        response = await self.client.request(method, url, headers=self.hr.headers, json=body)
        assert response.is_success, response.text
        return response.json()

    async def approved_by_the_manager(self, entity_type: str) -> None:
        """Whoever the employee reports to when they ask decides."""
        organization_id = self.workforce.organization_id
        workflow_id = await published_workflow(
            self.session, organization_id, [step(1, "direct_manager")], entity_type=entity_type
        )
        await request_type(
            self.session, organization_id, workflow_id, None, entity_type=entity_type
        )
        await self.session.commit()

    async def hired(self) -> Person:
        """Taken on in one request, then given an account."""
        records = self.workforce.records
        kind = await EmploymentTypeFactory().create(
            self.session, organization_id=self.workforce.organization_id
        )
        user = await self.workforce.staff.factories.users.create(self.session)
        kind_id, user_id = kind.id, user.id
        await self.session.commit()
        employee = {
            "employee_code": "SYN-HIRED",
            "full_name_en": "Synthetic Newcomer",
            "branch_id": str(records.branch_id),
            "department_id": str(records.department_id),
            "manager_employee_id": str(self.manager.employee_id),
            "joined_on": str(day(0)),
        }
        hired = await self.send(
            "POST",
            ONBOARDINGS,
            {
                "employee": employee,
                "contract": {"employment_type_id": str(kind_id), "notice_days": 30},
                "personal_details": dict(PERSONAL),
                "emergency_contacts": [dict(CONTACT)],
            },
        )
        linked = {"version": hired["version"], "user_id": str(user_id)}
        await self.send("PATCH", f"{EMPLOYEES}/{hired['id']}", linked)
        return Person(user_id, uuid.UUID(hired["id"]))

    async def balance(self, person: Person, type_id: uuid.UUID) -> Decimal:
        """What the employee sees, which is always what their ledger adds up to."""
        figures = await self.desk.figures(person, type_id)
        ledger = await self.desk.ledger(person, type_id)
        balance = Decimal(figures["balance"])
        assert balance == sum(days for entries in ledger.values() for _, days in entries)
        return balance


@pytest.fixture
async def company(settings: Settings, db_session: AsyncSession) -> AsyncIterator[Company]:
    factories, grants = AccessFactories(), GrantTable()
    records = await factories.organization_with_access(db_session)
    workforce = Workforce(db_session, Staff(db_session, factories, records), grants)
    async with module_client(settings, db_session, grants, *MODULES, extend=_switched_on) as client:
        clock = Timeclock(client, workforce)
        app = app_of(client)
        for current_time in (attendance_time, leave_time, timesheet_time):
            app.dependency_overrides[current_time] = lambda: clock.now
        context = JobContext(job_sessions(db_session), get_registry(app), settings)
        hr = workforce.caller(await workforce.person(), *HR_PERMISSIONS)
        yield Company(
            client,
            workforce,
            clock,
            Desk(client, workforce, context),
            Office(client, workforce),
            hr,
            await workforce.person(),
        )


async def test_hr_enters_somebody_once(company: Company) -> None:
    """D1: the record, the restricted details, and the contract come of one request."""
    newcomer = await company.hired()
    own = f"{EMPLOYEES}/{newcomer.employee_id}"
    record = await company.send("GET", own)
    assert (record["status"], record["user_id"]) == ("active", str(newcomer.user_id))
    assert record["manager"]["id"] == str(company.manager.employee_id)
    details = await company.send("GET", f"{own}/personal-details")
    assert (details["has_national_id"], details["nationality_code"]) == (
        True,
        PERSONAL["nationality_code"],
    )
    [contact] = (await company.send("GET", f"{own}/emergency-contacts"))["items"]
    assert contact["name"] == CONTACT["name"]
    [contract] = (await company.send("GET", f"{own}/contracts"))["items"]
    assert (contract["starts_on"], contract["notice_days"]) == (record["joined_on"], 30)
    found = await company.send("GET", f"{EMPLOYEES}?q=SYN-HIRED")
    assert len(found["items"]) == 1


async def test_a_week_becomes_what_payroll_reads(company: Company) -> None:
    """D2: attendance, overtime, leave, and the timesheet, each decided by the direct manager."""
    clock, desk, office, manager = company.clock, company.desk, company.office, company.manager
    for entity_type in (LEAVE_REQUEST, OVERTIME, TIMESHEET):
        await company.approved_by_the_manager(entity_type)
    newcomer = await company.hired()
    schedule = {
        "employee_ids": [str(newcomer.employee_id)],
        "work_schedule_id": str(await company.workforce.week()),
        "starts_on": str(day(0)),
    }
    await company.send("POST", SCHEDULE_ASSIGNMENTS, schedule)
    await clock.settings(absences_from=day(0))
    annual = await desk.leave_type()
    await desk.policy(annual, 24)
    await desk.settle(clock.now)
    given = await company.balance(newcomer, annual)
    assert given > 2

    # Sunday as planned. On Monday two hours more, which the manager approves.
    await clock.checked(newcomer, "0 08:00", "0 16:00")
    more = {"work_date": str(day(1)), "minutes": 120, "reason": "Synthetic reason"}
    asked = await clock.post(OVERTIME_REQUESTS, newcomer, more)
    assert asked.status_code == 201, asked.text
    assert (await clock.decide(manager)).status_code == 200
    await clock.checked(newcomer, "1 08:00", "1 18:00")

    # Tuesday off comes off the balance once it is approved. Thursday off isn't taken after all.
    time_off = await desk.asked(newcomer, asking(annual, 2))
    assert await company.balance(newcomer, annual) == given
    assert (await desk.decide(manager)).status_code == 200
    thursday = await desk.approved(newcomer, manager, asking(annual, 4))
    assert await company.balance(newcomer, annual) == given - 2
    assert (await desk.act(newcomer, thursday, "cancel")).status_code == 200
    assert await company.balance(newcomer, annual) == given - 1

    # Half an hour late on Wednesday.
    await clock.checked(newcomer, "3 08:30", "3 16:00")
    await clock.checked(newcomer, "4 08:00", "4 16:00")
    # Each day is closed overnight, also one that nobody came on.
    await close_days(desk.context, at("5 12:00"))
    days = await clock.days(newcomer, 0, 4)
    assert [each["time_off"] is not None for each in days] == [False, False, True, False, False]
    came = [each["attendance"] and each["attendance"]["status"] for each in days]
    assert came == ["present", "present", None, "present", "present"]

    activity = await office.activity()
    minutes = {0: 480, 1: 600, 3: 450, 4: 480}
    sheet = await office.sent(newcomer, *[worked(activity, *each) for each in minutes.items()])
    assert (await office.decide(manager)).status_code == 200

    period = f"?start_date={day(0)}&end_date={day(6)}&q=SYN-HIRED"
    [report] = (await company.send("GET", f"{REPORT}{period}"))["items"]
    # The day off isn't one of the planned days.
    assert (report["planned_days"], report["attended_days"], report["leave_days"]) == (4, 4, "1")
    assert (report["absent_days"], report["late_minutes"]) == (0, 30)
    assert (report["worked_minutes"], report["overtime_minutes"]) == (sum(minutes.values()), 120)
    approved = await company.send("GET", f"{SHEETS}/{sheet['id']}")
    assert (approved["status"], approved["minutes"]) == ("approved", report["worked_minutes"])
    leave = await desk.read(newcomer, time_off)
    assert (leave["status"], leave["days"]) == ("approved", "1.00")

    # Overtime, two kinds of leave, and the sheet: the audit trail says who decided.
    action = WorkflowAction.action == ActionType.APPROVE
    deciders = await company.session.execute(select(WorkflowAction.actor_user_id).where(action))
    assert Counter(deciders.scalars()) == {manager.user_id: 4}
