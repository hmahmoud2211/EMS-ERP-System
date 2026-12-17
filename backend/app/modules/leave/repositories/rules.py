"""Queries for the rules of leave types (Rule §11: never commits)."""

import uuid
from collections import defaultdict
from collections.abc import Collection

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.leave.enums import LeaveAccrual
from app.modules.leave.models import LeavePolicy, LeavePolicyStep
from app.modules.leave.rules import Rule, Step


class PolicyRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def steps(
        self, policy_ids: Collection[uuid.UUID]
    ) -> dict[uuid.UUID, list[LeavePolicyStep]]:
        """By policy, in order of service."""
        by_policy: dict[uuid.UUID, list[LeavePolicyStep]] = defaultdict(list)
        if policy_ids:
            step = LeavePolicyStep
            statement = (
                select(step)
                .where(
                    step.organization_id == self.organization_id,
                    step.leave_policy_id.in_(policy_ids),
                )
                .order_by(step.leave_policy_id, step.after_months)
            )
            for each in (await self.session.execute(statement)).scalars():
                by_policy[each.leave_policy_id].append(each)
        return by_policy

    async def rules(
        self, type_ids: Collection[uuid.UUID] | None = None
    ) -> dict[uuid.UUID, list[Rule]]:
        """By leave type: those given, or all."""
        statement = select(LeavePolicy).where(LeavePolicy.organization_id == self.organization_id)
        if type_ids is not None:
            statement = statement.where(LeavePolicy.leave_type_id.in_(type_ids))
        policies = (await self.session.execute(statement)).scalars().all()
        steps = await self.steps([policy.id for policy in policies])
        by_type: dict[uuid.UUID, list[Rule]] = defaultdict(list)
        for policy in policies:
            by_type[policy.leave_type_id].append(_rule(policy, steps[policy.id]))
        return by_type


def _rule(policy: LeavePolicy, steps: Collection[LeavePolicyStep]) -> Rule:
    return Rule(
        policy_id=policy.id,
        branch_id=policy.branch_id,
        starts_on=policy.starts_on,
        ends_on=policy.ends_on,
        accrual=LeaveAccrual(policy.accrual) if policy.accrual is not None else None,
        steps=tuple(Step(step.after_months, step.days) for step in steps),
        carryover_max_days=policy.carryover_max_days,
        carryover_expires_after_months=policy.carryover_expires_after_months,
        notice_days=policy.notice_days,
        backdated_days=policy.backdated_days,
        max_days_per_request=policy.max_days_per_request,
        available_after_months=policy.available_after_months,
        document_after_days=policy.document_after_days,
    )
