"""Test support for leave: types, policies, and what employees have left, at the time a test sets
(D-107).

`Desk.now` is what the module takes for the time: a Sunday in March 2027, 10:00 in Cairo, unless a
test moves it. Everybody joined on 2026-01-04. Types and policies are made directly, as the
services would leave them. Everything is synthetic: the numbers are nobody's policy.
"""

import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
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
from app.modules.attendance.tests import support as attendance
from app.modules.attendance.tests.support import Workforce, at, day
from app.modules.leave.enums import LeaveAccrual
from app.modules.leave.models import (
    LEAVE_REQUEST,
    LeaveLedgerEntry,
    LeavePolicy,
    LeavePolicyStep,
    LeaveType,
)
from app.modules.leave.permissions import PERMISSIONS
from app.modules.leave.services.following import follow_rules
from app.shared.registries import ModuleRegistry
from app.shared.services.configuration import FeatureFlagDefinition
from app.shared.services.jobs import JobContext
from tests.support.access import Caller

MODULES: Final = (*attendance.MODULES, "leave")
ALL_PERMISSIONS: Final = tuple(definition.code for definition in PERMISSIONS)
TYPES: Final = "/api/v1/leave-types"
POLICIES: Final = "/api/v1/leave-policies"
SETTINGS: Final = "/api/v1/leave-settings"
BALANCES: Final = "/api/v1/leave-balances"
OWN_BALANCES: Final = "/api/v1/me/leave-balances"
LEDGER: Final = "/api/v1/leave-ledger-entries"
OWN_LEDGER: Final = "/api/v1/me/leave-ledger-entries"
ADJUSTMENTS: Final = "/api/v1/leave-adjustments"
REQUESTS: Final = "/api/v1/leave-requests"
OWN_REQUESTS: Final = "/api/v1/me/leave-requests"
PREVIEW: Final = f"{REQUESTS}/actions/preview"
ENTRIES: Final = "/api/v1/leave-entries"
CALENDAR: Final = "/api/v1/leave-calendar"
TASKS: Final = "/api/v1/approval-tasks"
NEW_YEAR: Final = date(2027, 1, 1)


def switched_on(registry: ModuleRegistry) -> None:
    """The module's flag starts off until Phase 3 passes its gate."""
    attendance.switched_on(registry)
    flag = FeatureFlagDefinition("module.leave", default=True)
    registry.feature_flags[flag.key] = flag


def asking(type_id: uuid.UUID, first: int, last: int | None = None, **more: Any) -> dict[str, Any]:
    """Leave from one `day` to another."""
    days = {"starts_on": str(day(first)), "ends_on": str(day(first if last is None else last))}
    return {"leave_type_id": str(type_id)} | days | more


@dataclass
class Desk:
    client: httpx.AsyncClient
    workforce: Workforce
    context: JobContext
    now: datetime = field(default_factory=lambda: at("0 10:00"))

    @property
    def organization_id(self) -> uuid.UUID:
        return self.workforce.organization_id

    def caller(self, person: Person) -> Caller:
        """With no permission at all."""
        return Caller(person.user_id, self.organization_id)

    async def person(self) -> Person:
        """Who works Sunday to Thursday, 08:00 to 16:00."""
        person = await self.workforce.person()
        await self.workforce.assigned(person, await self.workforce.week(), date(2026, 1, 4))
        return person

    async def leave_type(self, **values: Any) -> uuid.UUID:
        """Paid, with a balance, counted in working days, unless it says otherwise."""
        self.workforce._sequence += 1
        number = self.workforce._sequence
        defaults = {"code": f"LEAVE{number:03d}", "name_en": f"Synthetic leave {number:03d}"}
        leave_type = LeaveType(
            id=uuid.uuid7(), organization_id=self.organization_id, **(defaults | values)
        )
        self.workforce.session.add(leave_type)
        await self.workforce.session.commit()
        return leave_type.id

    async def policy(
        self, type_id: uuid.UUID, days: int | dict[int, int] | None = 24, **values: Any
    ) -> uuid.UUID:
        """The organization's, from 2027 on: that many days a year, given at once. `days` may be
        steps, or None for a type without a balance."""
        defaults: dict[str, Any] = {"starts_on": NEW_YEAR}
        if days is not None:
            defaults["accrual"] = LeaveAccrual.YEARLY
        policy = LeavePolicy(
            id=uuid.uuid7(),
            organization_id=self.organization_id,
            leave_type_id=type_id,
            **(defaults | values),
        )
        session = self.workforce.session
        session.add(policy)
        await session.flush()
        steps = days if isinstance(days, dict) else {} if days is None else {0: days}
        session.add_all(
            LeavePolicyStep(
                organization_id=self.organization_id,
                leave_policy_id=policy.id,
                after_months=months,
                days=Decimal(each),
            )
            for months, each in steps.items()
        )
        await session.commit()
        return policy.id

    async def annual(self, days: int = 24, **values: Any) -> uuid.UUID:
        """A type with that policy, whose days have been given."""
        type_id = await self.leave_type()
        await self.policy(type_id, days, **values)
        await self.settle()
        return type_id

    async def settle(self, now: datetime | None = None) -> int:
        """Runs the job, which commits in sessions of its own."""
        done = await follow_rules(self.context, now or self.now)
        self.workforce.session.expire_all()
        return done

    async def approved_by(self, *approvers: Person, cancellable: bool = True) -> uuid.UUID:
        """Sets up the approval of leave. Returns the request type."""
        session = self.workforce.session
        steps = [user_step(number, each) for number, each in enumerate(approvers, start=1)]
        workflow_id = await published_workflow(
            session,
            self.organization_id,
            steps,
            entity_type=LEAVE_REQUEST,
            cancellable_in_review=cancellable,
        )
        kind = await request_type(
            session, self.organization_id, workflow_id, None, entity_type=LEAVE_REQUEST
        )
        kind_id = kind.id
        await session.commit()
        return kind_id

    async def post(
        self, url: str, caller: Caller | Person, body: dict[str, Any], **headers: str
    ) -> httpx.Response:
        caller = self.caller(caller) if isinstance(caller, Person) else caller
        return await self.client.post(url, headers=caller.headers | headers, json=body)

    async def get(self, url: str, caller: Caller | Person, **params: Any) -> Any:
        caller = self.caller(caller) if isinstance(caller, Person) else caller
        response = await self.client.get(url, headers=caller.headers, params=params)
        assert response.status_code == 200, response.text
        return response.json()

    async def asked(self, person: Person, body: dict[str, Any]) -> dict[str, Any]:
        response = await self.post(REQUESTS, person, body)
        assert response.status_code == 201, response.text
        leave: dict[str, Any] = response.json()
        return leave

    async def act(
        self, caller: Caller | Person, leave: dict[str, Any], action: str, **body: Any
    ) -> httpx.Response:
        url = f"{REQUESTS}/{leave['id']}/actions/{action}"
        return await self.post(url, caller, {"version": leave["version"]} | body)

    async def read(self, caller: Caller | Person, leave: dict[str, Any]) -> dict[str, Any]:
        read: dict[str, Any] = await self.get(f"{REQUESTS}/{leave['id']}", caller)
        return read

    async def decide(self, approver: Person, action: str = "approve") -> httpx.Response:
        """Their latest approval task."""
        caller = self.workforce.caller(approver, "approvals.tasks.act")
        task_id = await latest_task(self.workforce.session, approver)
        body = {"comment": "Synthetic reason"}
        return await self.post(f"{TASKS}/{task_id}/actions/{action}", caller, body)

    async def approved(
        self, person: Person, approver: Person, body: dict[str, Any]
    ) -> dict[str, Any]:
        leave = await self.asked(person, body)
        decided = await self.decide(approver)
        assert decided.status_code == 200, decided.text
        return await self.read(person, leave)

    async def figures(self, person: Person, type_id: uuid.UUID) -> dict[str, Any]:
        """Their own balance of a type."""
        read = await self.get(OWN_BALANCES, person)
        [found] = [
            each["figures"] for each in read["balances"] if each["leave_type"]["id"] == str(type_id)
        ]
        figures: dict[str, Any] = found
        return figures

    async def ledger(
        self, person: Person, type_id: uuid.UUID
    ) -> dict[str, list[tuple[date, Decimal]]]:
        """Their entries of a type, by kind, in the order they were written."""
        entry = LeaveLedgerEntry
        statement = (
            select(entry)
            .where(entry.employee_id == person.employee_id, entry.leave_type_id == type_id)
            .order_by(entry.id)
            .execution_options(populate_existing=True)
        )
        by_kind = defaultdict(list)
        for each in (await self.workforce.session.execute(statement)).scalars():
            by_kind[each.kind].append((each.effective_on, each.days))
        return dict(by_kind)
