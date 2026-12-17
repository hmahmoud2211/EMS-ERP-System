"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The records are one organization's. Nothing uses the type and the policy that the table acts on, so
both can be deleted. The leave was asked for by the person, and nobody is there to approve it.
"""

import uuid
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any, Final

from app.modules.approvals.interface import InstanceStatus
from app.modules.approvals.tests.support import Person
from app.modules.attendance.tests.support import Workforce, day
from app.modules.leave import permissions
from app.modules.leave.enums import LeaveEntryKind, LeaveOrigin
from app.modules.leave.models import LeaveLedgerEntry, LeavePolicy, LeaveRequest, LeaveType
from app.modules.leave.tests.desk import (
    ADJUSTMENTS,
    BALANCES,
    CALENDAR,
    ENTRIES,
    LEDGER,
    NEW_YEAR,
    OWN_BALANCES,
    OWN_LEDGER,
    OWN_REQUESTS,
    POLICIES,
    PREVIEW,
    REQUESTS,
    SETTINGS,
    TYPES,
)
from tests.support.api import MEMBER, Endpoint


@dataclass(frozen=True)
class LeaveRecords:
    person: Person
    leave_type_id: uuid.UUID
    # Without a balance, so that HR can enter leave of it.
    unpaid_type_id: uuid.UUID
    leave_policy_id: uuid.UUID
    ledger_entry_id: uuid.UUID
    leave_request_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        # Balances are an employee's, and the leave year is the organization's.
        if resource in {"balance", "settings"}:
            return self.person.employee_id
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> LeaveRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    ids = [uuid.uuid7() for _ in range(5)]
    return LeaveRecords(Person(uuid.uuid7(), uuid.uuid7()), *ids)


async def leave_records(workforce: Workforce) -> LeaveRecords:
    """Somebody who works Sunday to Thursday, with five days given and one leave asked for."""
    person = await workforce.person()
    await workforce.assigned(person, await workforce.week(), date(2026, 1, 4))
    keys: dict[str, Any] = {"organization_id": workforce.organization_id}
    unused, given, unpaid = (
        LeaveType(
            id=uuid.uuid7(),
            code=uuid.uuid4().hex[:12].upper(),
            name_en="Synthetic leave",
            has_balance=has_balance,
            **keys,
        )
        for has_balance in (True, True, False)
    )
    types = [each.id for each in (unused, given, unpaid)]
    policy = LeavePolicy(
        id=uuid.uuid7(), leave_type_id=unpaid.id, starts_on=NEW_YEAR, ends_on=day(100), **keys
    )
    of_them = {"employee_id": person.employee_id, "leave_type_id": given.id}
    entry = LeaveLedgerEntry(
        id=uuid.uuid7(),
        kind=LeaveEntryKind.ACCRUAL,
        effective_on=NEW_YEAR,
        days=Decimal(5),
        **of_them,
        **keys,
    )
    request = LeaveRequest(
        id=uuid.uuid7(),
        number=f"LVE-{uuid.uuid4().hex[:8]}",
        origin=LeaveOrigin.REQUEST,
        status=InstanceStatus.IN_REVIEW,
        starts_on=day(7),
        ends_on=day(7),
        days=Decimal(1),
        file_ids=[],
        **of_them,
        **keys,
    )
    ids = [policy.id, entry.id, request.id]
    workforce.session.add_all([unused, given, unpaid])
    await workforce.session.flush()
    workforce.session.add_all([policy, entry, request])
    await workforce.session.commit()
    return LeaveRecords(person, types[0], types[2], *ids)


type LeaveEndpoint = Endpoint[LeaveRecords]


def _type(_: LeaveRecords) -> dict[str, Any]:
    return {"code": "ANNUAL", "name_en": "Synthetic annual"}


def _renamed(_: LeaveRecords) -> dict[str, Any]:
    return {"version": 1, "name_ar": "تجريبي"}


def _unchanged(_: LeaveRecords) -> dict[str, Any]:
    return {"version": 1}


def _policy(records: LeaveRecords) -> dict[str, Any]:
    steps = [{"after_months": 0, "days": "5"}]
    return {
        "leave_type_id": str(records.leave_type_id),
        "starts_on": str(NEW_YEAR),
        "accrual": "yearly",
        "steps": steps,
    }


def _noticed(_: LeaveRecords) -> dict[str, Any]:
    return {"version": 1, "notice_days": 2}


def _settings(_: LeaveRecords) -> dict[str, Any]:
    return {"year_start_month": 1}


def _asked(records: LeaveRecords) -> dict[str, Any]:
    days = {"starts_on": str(day(14)), "ends_on": str(day(15))}
    return {"leave_type_id": str(records.unpaid_type_id)} | days


def _asked_again(records: LeaveRecords) -> dict[str, Any]:
    return _asked(records) | {"version": 1}


def _entry(records: LeaveRecords) -> dict[str, Any]:
    reason = {"reason": "Synthetic reason"}
    return _asked(records) | reason | {"employee_id": str(records.person.employee_id)}


def _adjustment(records: LeaveRecords) -> dict[str, Any]:
    return {
        "employee_id": str(records.person.employee_id),
        "leave_type_id": str(records.leave_type_id),
        "effective_on": str(NEW_YEAR),
        "days": "1",
        "reason": "Synthetic reason",
    }


def _papers(_: LeaveRecords) -> dict[str, Any]:
    return {"version": 1, "file_ids": [str(uuid.uuid7())]}


VIEW = permissions.VIEW
TYPES_MANAGE, POLICIES_MANAGE = permissions.TYPES_MANAGE, permissions.POLICIES_MANAGE
_TYPE, _POLICY, _REQUEST = f"{TYPES}/{{id}}", f"{POLICIES}/{{id}}", f"{REQUESTS}/{{id}}"

ENDPOINTS: Final[list[LeaveEndpoint]] = [
    Endpoint("GET", TYPES, VIEW, "leave_type"),
    Endpoint("GET", _TYPE, VIEW, "leave_type"),
    Endpoint("POST", TYPES, TYPES_MANAGE, "leave_type", _type),
    Endpoint("PATCH", _TYPE, TYPES_MANAGE, "leave_type", _renamed),
    Endpoint("POST", f"{_TYPE}/actions/activate", TYPES_MANAGE, "leave_type", _unchanged),
    Endpoint("POST", f"{_TYPE}/actions/deactivate", TYPES_MANAGE, "leave_type", _unchanged),
    Endpoint("DELETE", _TYPE, TYPES_MANAGE, "leave_type"),
    Endpoint("GET", POLICIES, VIEW, "leave_policy"),
    Endpoint("GET", _POLICY, VIEW, "leave_policy"),
    Endpoint("POST", POLICIES, POLICIES_MANAGE, "leave_policy", _policy),
    Endpoint("PATCH", _POLICY, POLICIES_MANAGE, "leave_policy", _noticed),
    Endpoint("DELETE", _POLICY, POLICIES_MANAGE, "leave_policy"),
    Endpoint("GET", SETTINGS, VIEW, "settings"),
    Endpoint("PUT", SETTINGS, POLICIES_MANAGE, "settings", _settings),
    Endpoint("GET", BALANCES, VIEW, "balance"),
    Endpoint("GET", f"{BALANCES}/{{id}}", VIEW, "balance"),
    Endpoint("GET", LEDGER, VIEW, "ledger_entry"),
    Endpoint(
        "POST", ADJUSTMENTS, permissions.BALANCES_ADJUST, "ledger_entry", _adjustment, keyed=True
    ),
    Endpoint("GET", REQUESTS, VIEW, "leave_request"),
    Endpoint("POST", ENTRIES, permissions.REQUESTS_MANAGE, "leave_request", _entry),
    Endpoint(
        "GET",
        CALENDAR,
        permissions.CALENDAR_VIEW,
        "leave_request",
        query=f"start_date={day(0)}&end_date={day(30)}",
    ),
]

# What is one's own needs no permission. Who reads a leave, and who changes it, is tested with it.
OWN_ENDPOINTS: Final[list[LeaveEndpoint]] = [
    Endpoint("GET", OWN_BALANCES, MEMBER, "balance"),
    Endpoint("GET", OWN_LEDGER, MEMBER, "ledger_entry"),
    Endpoint("GET", OWN_REQUESTS, MEMBER, "leave_request"),
    Endpoint("POST", PREVIEW, MEMBER, "leave_request", _asked),
    Endpoint("POST", REQUESTS, MEMBER, "leave_request", _asked),
    Endpoint("GET", _REQUEST, MEMBER, "leave_request"),
    Endpoint("POST", f"{_REQUEST}/actions/resubmit", MEMBER, "leave_request", _asked_again),
    Endpoint("POST", f"{_REQUEST}/actions/cancel", MEMBER, "leave_request", _unchanged),
    Endpoint("POST", f"{_REQUEST}/actions/add-documents", MEMBER, "leave_request", _papers),
]
