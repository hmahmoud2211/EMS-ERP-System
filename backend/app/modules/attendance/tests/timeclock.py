"""Test support for recorded attendance: days at work over the API, at the times a test sets
(D-104).

`Timeclock.now` is what the module takes for the time: the moments here are Cairo's, two hours
ahead of UTC, and count days from `SUNDAY`. Everything is synthetic.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Final

import httpx
from sqlalchemy import select

from app.modules.approvals.tests.requests import request_type
from app.modules.approvals.tests.support import (
    Person,
    latest_task,
    published_workflow,
    user_step,
)
from app.modules.attendance.models import CORRECTION, AttendanceRecord, AttendanceSettings, Stay
from app.modules.attendance.tests.support import Workforce, at, day
from tests.support.access import Caller

NOW: Final = "/api/v1/me/attendance"
OWN_DAYS: Final = "/api/v1/me/attendance-days"
ATTENDANCE_DAYS: Final = "/api/v1/attendance-days"
BOARD: Final = "/api/v1/attendance-board"
REPORT: Final = "/api/v1/attendance-report"
SETTINGS: Final = "/api/v1/attendance-settings"
CORRECTIONS: Final = "/api/v1/attendance-corrections"
ENTRIES: Final = "/api/v1/attendance-entries"
OVERTIME_REQUESTS: Final = "/api/v1/overtime-requests"
TASKS: Final = "/api/v1/approval-tasks"


def stay(start: str, end: str, **values: Any) -> dict[str, Any]:
    """One that a correction asks for."""
    return {"check_in_at": at(start).isoformat(), "check_out_at": at(end).isoformat()} | values


@dataclass
class Timeclock:
    client: httpx.AsyncClient
    workforce: Workforce
    now: datetime = field(default_factory=lambda: at("0 08:00"))

    def caller(self, person: Person) -> Caller:
        """With no permission at all."""
        return Caller(person.user_id, self.workforce.organization_id)

    async def check(
        self, person: Person, action: str, moment: str | None = None, **body: Any
    ) -> httpx.Response:
        """`in` or `out`, at the moment: the clock moves to it."""
        if moment is not None:
            self.now = at(moment)
        return await self.client.post(
            f"{NOW}/actions/check-{action}",
            headers=self.caller(person).headers | {"Idempotency-Key": str(uuid.uuid7())},
            json=body,
        )

    async def checked(self, person: Person, *moments: str, **body: Any) -> dict[str, Any]:
        """In at the first moment, out at the next, and so on. Where the day stands after it."""
        answer: dict[str, Any] = {}
        for index, moment in enumerate(moments):
            action, sent = ("out", {}) if index % 2 else ("in", body)
            response = await self.check(person, action, moment, **sent)
            assert response.status_code == 200, response.text
            answer = response.json()
        return answer

    async def state(self, person: Person, moment: str | None = None) -> dict[str, Any]:
        if moment is not None:
            self.now = at(moment)
        response = await self.client.get(NOW, headers=self.caller(person).headers)
        assert response.status_code == 200, response.text
        state: dict[str, Any] = response.json()
        return state

    async def days(self, person: Person, first: int = 0, last: int | None = None) -> list[Any]:
        """Their own days."""
        params = {"start_date": str(day(first)), "end_date": str(day(last or first))}
        headers = self.caller(person).headers
        response = await self.client.get(OWN_DAYS, headers=headers, params=params)
        assert response.status_code == 200, response.text
        days: list[Any] = response.json()["days"]
        return days

    async def came_to(self, person: Person, number: int = 0) -> tuple[str, int, int, int, int]:
        """The status of a day, and its minutes: worked, late, left early, and extra."""
        [found] = await self.days(person, number)
        came = found["attendance"]
        return (
            came["status"],
            came["worked_minutes"],
            came["late_minutes"],
            came["early_leave_minutes"],
            came["extra_minutes"],
        )

    async def post(self, url: str, caller: Caller | Person, body: dict[str, Any]) -> httpx.Response:
        caller = self.caller(caller) if isinstance(caller, Person) else caller
        return await self.client.post(url, headers=caller.headers, json=body)

    async def settings(self, **values: Any) -> None:
        self.workforce.session.add(
            AttendanceSettings(
                id=uuid.uuid7(), organization_id=self.workforce.organization_id, **values
            )
        )
        await self.workforce.session.commit()

    async def record(self, person: Person, number: int = 0) -> AttendanceRecord:
        statement = (
            select(AttendanceRecord)
            .where(
                AttendanceRecord.employee_id == person.employee_id,
                AttendanceRecord.work_date == day(number),
            )
            .execution_options(populate_existing=True)
        )
        return (await self.workforce.session.execute(statement)).scalar_one()

    async def stays(self, person: Person) -> list[Stay]:
        """Every one there ever was, also those that a correction replaced."""
        statement = select(Stay).where(Stay.employee_id == person.employee_id)
        statement = statement.order_by(Stay.check_in_at, Stay.id)
        rows = await self.workforce.session.execute(
            statement.execution_options(populate_existing=True)
        )
        return list(rows.scalars())

    async def approved_by(
        self, *approvers: Person, entity_type: str = CORRECTION, cancellable: bool = True
    ) -> uuid.UUID:
        """Sets up the approval of corrections, or of overtime. Returns the request type."""
        session, organization_id = self.workforce.session, self.workforce.organization_id
        steps = [user_step(number, each) for number, each in enumerate(approvers, start=1)]
        workflow_id = await published_workflow(
            session,
            organization_id,
            steps,
            entity_type=entity_type,
            cancellable_in_review=cancellable,
        )
        kind = await request_type(
            session, organization_id, workflow_id, None, entity_type=entity_type
        )
        kind_id = kind.id
        await session.commit()
        return kind_id

    async def decide(self, approver: Person, action: str = "approve") -> httpx.Response:
        """Their latest approval task."""
        caller = self.workforce.caller(approver, "approvals.tasks.act")
        task_id = await latest_task(self.workforce.session, approver)
        body = {"comment": "Synthetic reason"}
        return await self.post(f"{TASKS}/{task_id}/actions/{action}", caller, body)
