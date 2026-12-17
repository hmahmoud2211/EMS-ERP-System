"""Test support for timesheets: what people worked on, their weeks, and who approves them, at the
time a test sets (D-109).

`Office.now` is what the module takes for the time: a Thursday in March 2027, 17:00 in Cairo, unless
a test moves it. Its week began on a Sunday, `day(0)`. Everybody joined on 2026-01-04. Everything is
synthetic.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Final

import httpx

from app.modules.approvals.tests.requests import approved_through, decide_latest
from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import at, day
from app.modules.calendar.tests import support as calendar
from app.modules.calendar.tests.support import Agenda
from app.modules.timesheets.models import TIMESHEET, ActivityCode
from app.modules.timesheets.permissions import PERMISSIONS
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from tests.support.access import Caller

MODULES: Final = (*calendar.MODULES, "timesheets")
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
ACTIVITIES: Final = "/api/v1/activity-codes"
SETTINGS: Final = "/api/v1/timesheet-settings"
SHEETS: Final = "/api/v1/timesheets"
OWN_SHEETS: Final = "/api/v1/me/timesheets"
WEEKS: Final = "/api/v1/me/timesheet-weeks"
BOARD: Final = "/api/v1/timesheet-board"


def switched_on(registry: ModuleRegistry) -> None:
    """The module's flag starts off until Phase 3 passes its gate."""
    flag = FeatureFlagDefinition("module.timesheets", default=True)
    registry.feature_flags[flag.key] = flag


def worked(activity_id: uuid.UUID, number: int = 0, minutes: int = 480, **more: Any) -> Any:
    """An entry: time of `day(number)`."""
    entry = {"activity_code_id": str(activity_id), "work_date": str(day(number))}
    return entry | {"minutes": minutes} | more


@dataclass
class Office:
    client: httpx.AsyncClient
    agenda: Agenda
    now: datetime = field(default_factory=lambda: at("4 17:00"))

    @property
    def organization_id(self) -> uuid.UUID:
        return self.agenda.organization_id

    async def person(self, **options: Any) -> Person:
        return await self.agenda.person(**options)

    def caller(self, person: Caller | Person) -> Caller:
        """A person with no permission at all."""
        if isinstance(person, Caller):
            return person
        return Caller(person.user_id, self.organization_id)

    async def activity(self, **values: Any) -> uuid.UUID:
        self.agenda._sequence += 1
        number = self.agenda._sequence
        defaults = {"code": f"ACT{number:03d}", "name_en": f"Synthetic activity {number:03d}"}
        activity = ActivityCode(
            id=uuid.uuid7(), organization_id=self.organization_id, **(defaults | values)
        )
        self.agenda.session.add(activity)
        await self.agenda.session.commit()
        return activity.id

    async def cost_center(self, **values: Any) -> uuid.UUID:
        center = await self.agenda.staff.factories.cost_centers.create(
            self.agenda.session, organization_id=self.organization_id, **values
        )
        center_id = center.id
        await self.agenda.session.commit()
        return center_id

    async def approved_by(self, *approvers: Person, cancellable: bool = True) -> uuid.UUID:
        """Sets up the approval of timesheets. Returns the request type."""
        return await approved_through(
            self.agenda.session,
            self.organization_id,
            TIMESHEET,
            *approvers,
            cancellable=cancellable,
        )

    async def decide(self, approver: Person, action: str = "approve") -> httpx.Response:
        """Their latest approval task."""
        caller = self.agenda.caller(approver, "approvals.tasks.act")
        return await decide_latest(self.client, self.agenda.session, approver, caller, action)

    async def get(self, url: str, caller: Caller | Person, **params: Any) -> Any:
        headers = self.caller(caller).headers
        response = await self.client.get(url, headers=headers, params=params)
        assert response.status_code == 200, response.text
        return response.json()

    async def post(self, url: str, caller: Caller | Person, body: dict[str, Any]) -> httpx.Response:
        return await self.client.post(url, headers=self.caller(caller).headers, json=body)

    async def week(self, person: Person, number: int = 0) -> dict[str, Any]:
        """Their own week that `day(number)` is in."""
        week: dict[str, Any] = await self.get(f"{WEEKS}/{day(number)}", person)
        return week

    async def save(
        self, person: Person, *entries: Any, version: int | None = None, number: int = 0
    ) -> httpx.Response:
        """The week that `day(number)` is in."""
        body = {"version": version, "entries": list(entries)}
        headers = self.caller(person).headers
        return await self.client.put(f"{WEEKS}/{day(number)}", headers=headers, json=body)

    async def saved(
        self, person: Person, *entries: Any, version: int | None = None, number: int = 0
    ) -> dict[str, Any]:
        """The sheet after it."""
        response = await self.save(person, *entries, version=version, number=number)
        assert response.status_code == 200, response.text
        sheet: dict[str, Any] = response.json()["timesheet"]
        return sheet

    async def act(
        self, caller: Caller | Person, sheet: dict[str, Any], action: str, **body: Any
    ) -> httpx.Response:
        url = f"{SHEETS}/{sheet['id']}/actions/{action}"
        return await self.post(url, caller, {"version": sheet["version"]} | body)

    async def done(
        self, caller: Caller | Person, sheet: dict[str, Any], action: str, **body: Any
    ) -> dict[str, Any]:
        """The sheet after it."""
        response = await self.act(caller, sheet, action, **body)
        assert response.status_code == 200, response.text
        after: dict[str, Any] = response.json()
        return after

    async def read(self, caller: Caller | Person, sheet: dict[str, Any]) -> dict[str, Any]:
        read: dict[str, Any] = await self.get(f"{SHEETS}/{sheet['id']}", caller)
        return read

    async def sent(self, person: Person, *entries: Any) -> dict[str, Any]:
        """This week's, sent for approval."""
        return await self.done(person, await self.saved(person, *entries), "submit")

    async def approved(self, person: Person, approver: Person, *entries: Any) -> dict[str, Any]:
        sheet = await self.sent(person, *entries)
        decided = await self.decide(approver)
        assert decided.status_code == 200, decided.text
        return await self.read(person, sheet)
