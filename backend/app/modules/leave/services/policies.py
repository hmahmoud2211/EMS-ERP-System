"""The rules of a leave type, from one day to another (D-107).

A policy gives way to the next one, which starts the day after it. What was in force before the
current leave year stays as it was, since past balances were counted by it: it can only be given
a last day. Anything from this year on can change, and the ledger follows (`following`).
"""

import uuid
from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.leave.exceptions import LeaveError, leave_error
from app.modules.leave.models import LeavePolicy, LeavePolicyStep, LeaveType
from app.modules.leave.repositories.rules import PolicyRepository
from app.modules.leave.schemas.policies import LeavePolicyCreate, LeavePolicyUpdate
from app.modules.leave.services.following import emit_due
from app.modules.leave.services.policy_shape import check_shape
from app.modules.leave.services.setup import clock_of, lock_setup
from app.modules.leave.years import ONE_DAY
from app.modules.organizations.interface import Branch, find_all
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import (
    ReferenceCheck,
    apply,
    found,
    merged,
    organization_wide_scope,
)
from app.shared.services.versioning import ensure_version

_DAYS: Final = ("starts_on", "ends_on")
_STEPS: Final = "steps"


class LeavePolicyService:
    def __init__(self, session: AsyncSession, access: AccessContext, now: datetime) -> None:
        self.session = session
        self.organization_id = organization_wide_scope(access).organization_id
        self.now = now
        self.policies = RecordRepository(session, LeavePolicy, self.organization_id)
        self.types = RecordRepository(session, LeaveType, self.organization_id)

    async def create(self, payload: LeavePolicyCreate) -> LeavePolicy:
        """The one it follows gets the day before as its last, if it had none."""
        await lock_setup(self.session, self.organization_id)
        leave_type = await self._check_references(payload)
        values = payload.model_dump()
        await self._check_days(values)
        check_shape(leave_type, values)
        policy = LeavePolicy(id=uuid.uuid7(), organization_id=self.organization_id)
        steps = values.pop(_STEPS)
        apply(policy, values)
        await self._end_previous(policy)
        await self._check_free(policy)
        self.session.add(policy)
        await self._set_steps(policy, steps)
        return await self._committed(policy)

    async def update(self, policy_id: uuid.UUID, payload: LeavePolicyUpdate) -> LeavePolicy:
        await lock_setup(self.session, self.organization_id)
        policy = found(await self.policies.get(policy_id, lock=True))
        ensure_version(policy.version, payload.version)
        changes = payload.changes()
        if await self._is_past(policy):
            await self._check_ending(policy, changes)
        else:
            await self._check_days(merged(policy, changes, *_DAYS))
        current = {
            _STEPS: [
                {"after_months": step.after_months, "days": step.days}
                for step in (await self._steps(policy))
            ]
        }
        leave_type = found(await self.types.get(policy.leave_type_id))
        check_shape(leave_type, {**_columns(policy), **current, **changes})
        steps = changes.pop(_STEPS, None)
        if steps is not None:
            # They are rows of their own: touching the policy bumps its version as well.
            changes["updated_at"] = datetime.now(UTC)
        apply(policy, changes)
        with self.session.no_autoflush:  # The database would refuse the overlap with a 500.
            await self._check_free(policy)
        if steps is not None:
            await self._set_steps(policy, steps)
        return await self._committed(policy)

    async def delete(self, policy_id: uuid.UUID) -> None:
        """What it gave this year is taken back."""
        await lock_setup(self.session, self.organization_id)
        policy = found(await self.policies.get(policy_id, lock=True))
        if await self._is_past(policy):
            raise leave_error(LeaveError.POLICY_IN_USE)
        await self.session.delete(policy)
        await emit_due(self.session, self.organization_id)
        await self.session.commit()

    async def _check_references(self, payload: LeavePolicyCreate) -> LeaveType:
        references = ReferenceCheck()
        leave_type = references.check("leave_type_id", await self.types.get(payload.leave_type_id))
        if payload.branch_id is not None:
            ids = [payload.branch_id]
            branches = await find_all(self.session, self.organization_id, Branch, ids)
            references.check("branch_id", branches.get(payload.branch_id))
        references.raise_if_any()
        return found(leave_type)

    async def _year_start(self) -> date:
        return (await clock_of(self.session, self.organization_id, self.now)).year.start

    async def _is_past(self, policy: LeavePolicy) -> bool:
        return policy.starts_on < await self._year_start()

    async def _check_ending(self, policy: LeavePolicy, changes: Mapping[str, Any]) -> None:
        """Nothing but its last day, and not within a leave year that is over."""
        before = await self._year_start() - ONE_DAY
        ends = (policy.ends_on, changes.get("ends_on", policy.ends_on))
        if changes.keys() - {"ends_on"} or any(on is not None and on < before for on in ends):
            raise leave_error(LeaveError.POLICY_IN_USE)

    async def _check_days(self, days: Mapping[str, Any]) -> None:
        """From this leave year on, and in order."""
        first = await self._year_start()
        starts_on, ends_on = days["starts_on"], days["ends_on"]
        for name, on, earliest in (
            ("starts_on", starts_on, first),
            ("ends_on", ends_on, starts_on),
        ):
            if on is not None and on < earliest:
                detail = field_detail(
                    name, FieldErrorCode.OUT_OF_RANGE, {"min": earliest.isoformat()}
                )
                raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])

    async def _end_previous(self, policy: LeavePolicy) -> None:
        for other in await self._others(policy):
            if other.ends_on is None and other.starts_on < policy.starts_on:
                other.ends_on = policy.starts_on - ONE_DAY
        await self.session.flush()

    async def _check_free(self, policy: LeavePolicy) -> None:
        last = policy.ends_on or date.max
        for other in await self._others(policy):
            if other.starts_on <= last and policy.starts_on <= (other.ends_on or date.max):
                raise leave_error(LeaveError.POLICY_OVERLAP)

    async def _others(self, policy: LeavePolicy) -> Sequence[LeavePolicy]:
        """Of the same type, and the same branch or none."""
        return await self.policies.all(
            LeavePolicy.leave_type_id == policy.leave_type_id,
            LeavePolicy.branch_id.is_not_distinct_from(policy.branch_id),
            LeavePolicy.id != policy.id,
        )

    async def _steps(self, policy: LeavePolicy) -> Sequence[LeavePolicyStep]:
        repository = PolicyRepository(self.session, self.organization_id)
        return (await repository.steps([policy.id]))[policy.id]

    async def _set_steps(self, policy: LeavePolicy, steps: Sequence[Mapping[str, Any]]) -> None:
        await self.session.flush()
        for old in await self._steps(policy):
            await self.session.delete(old)
        await self.session.flush()
        self.session.add_all(
            LeavePolicyStep(organization_id=self.organization_id, leave_policy_id=policy.id, **step)
            for step in steps
        )
        await self.session.flush()

    async def _committed(self, policy: LeavePolicy) -> LeavePolicy:
        policy_id = policy.id
        await emit_due(self.session, self.organization_id)
        await self.session.commit()
        return found(await self.policies.get(policy_id))


def _columns(policy: LeavePolicy) -> dict[str, Any]:
    return {column.key: getattr(policy, column.key) for column in LeavePolicy.__table__.columns}
