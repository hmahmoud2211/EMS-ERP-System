"""Synthetic leave: four types, and a policy for each (D-107). Examples, not rules: no law or
contract says these numbers, and each organization enters its own (D-099).

A policy begins with the leave year that is running. The worker then gives everyone their days."""

from datetime import UTC, date, datetime
from functools import partial
from typing import Any, Final

from sqlalchemy import exists, select

from app.cli.seed.seeding import Seeding
from app.modules.leave.models import LeavePolicy, LeaveType
from app.modules.leave.permissions import POLICIES_MANAGE, TYPES_MANAGE
from app.modules.leave.schemas.policies import LeavePolicyCreate
from app.modules.leave.schemas.types import LeaveTypeCreate
from app.modules.leave.services.policies import LeavePolicyService
from app.modules.leave.services.setup import clock_of
from app.modules.leave.services.types import LeaveTypeService

# Code: (what the type is, what its policy says). `also` names the type it is taken off as well.
LEAVE: Final[dict[str, tuple[dict[str, Any], dict[str, Any]]]] = {
    "SYN-ANNUAL": (
        {
            "name_en": "Synthetic annual leave",
            "name_ar": "إجازة سنوية تجريبية",
            "allows_half_days": True,
        },
        {
            "accrual": "monthly",
            "steps": [{"after_months": 0, "days": "18"}, {"after_months": 60, "days": "24"}],
            "carryover_max_days": "5",
            "carryover_expires_after_months": 3,
            "notice_days": 2,
        },
    ),
    "SYN-CASUAL": (
        {
            "name_en": "Synthetic casual leave",
            "name_ar": "إجازة عارضة تجريبية",
            "also": "SYN-ANNUAL",
        },
        {
            "accrual": "yearly",
            "steps": [{"after_months": 0, "days": "3"}],
            "carryover_max_days": "0",
            "backdated_days": 1,
            "max_days_per_request": "1",
        },
    ),
    "SYN-SICK": (
        {"name_en": "Synthetic sick leave", "name_ar": "إجازة مرضية تجريبية", "has_balance": False},
        {"backdated_days": 7, "document_after_days": 2},
    ),
    "SYN-UNPAID": (
        {
            "name_en": "Synthetic unpaid leave",
            "name_ar": "إجازة بدون أجر تجريبية",
            "has_balance": False,
            "is_paid": False,
        },
        {"available_after_months": 6, "notice_days": 14, "max_days_per_request": "30"},
    ),
}


async def seed_leave(seeding: Seeding) -> None:
    now = datetime.now(UTC)
    types = LeaveTypeService(seeding.session, seeding.access(TYPES_MANAGE))
    for code, (terms, rules) in LEAVE.items():
        also = terms.get("also")
        payload = LeaveTypeCreate.model_validate(
            {"code": code, "also_deducts_from_id": seeding.ids[also] if also else None}
            | {name: value for name, value in terms.items() if name != "also"}
        )
        await seeding.ensure("leave types", code, LeaveType, partial(types.create, payload))
        await _policy(seeding, code, rules, now)


async def _policy(seeding: Seeding, code: str, rules: dict[str, Any], now: datetime) -> None:
    """Unless the type has one already."""
    type_id = seeding.ids[code]
    has_one = select(exists().where(LeavePolicy.leave_type_id == type_id))
    if (await seeding.session.execute(has_one)).scalar_one():
        return
    starts_on: date = (await clock_of(seeding.session, seeding.organization_id, now)).year.start
    payload = LeavePolicyCreate.model_validate(
        {"leave_type_id": type_id, "starts_on": starts_on} | rules
    )
    policies = LeavePolicyService(seeding.session, seeding.access(POLICIES_MANAGE), now)
    await policies.create(payload)
    seeding.created["leave policies"] += 1
