"""The kernel's approval registry and scheduled jobs: what modules may register (D-089)."""

import uuid
from collections.abc import Sequence
from datetime import timedelta
from typing import Any

import pytest
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import build_registry
from app.shared.registries import ModuleRegistry, RegistryError
from app.shared.services.approvables import (
    ApprovableType,
    ApprovalRegistry,
    ApprovalRegistryError,
    Fact,
    FactKind,
)
from app.shared.services.approvers import ApproverResolver, ResolutionContext
from app.shared.services.jobs import ScheduledJob


async def _hook(*_: object) -> None:
    return None


async def _nobody(_: AsyncSession, __: ResolutionContext, ___: Any) -> Sequence[uuid.UUID]:
    return []


async def _job(*_: object) -> int:
    return 0


class Empty(BaseModel):
    pass


def test_a_module_registers_its_own_types_once() -> None:
    registry = ApprovalRegistry()
    registry.add_types("hr", ApprovableType("hr.leave_request", _hook))
    with pytest.raises(ApprovalRegistryError, match="outside module"):
        registry.add_types("finance", ApprovableType("hr.overtime", _hook))
    with pytest.raises(ApprovalRegistryError, match="already registered"):
        registry.add_types("hr", ApprovableType("hr.leave_request", _hook))


@pytest.mark.parametrize("entity_type", ["leave_request", "hr.Leave", "hr.leave.request", "1hr.x"])
def test_an_entity_type_is_module_dot_entity(entity_type: str) -> None:
    with pytest.raises(ValueError, match=r"<module>\.<entity>"):
        ApprovableType(entity_type, _hook)


def test_a_type_may_not_declare_a_fact_twice_or_shadow_a_built_in() -> None:
    days = Fact("days", FactKind.DECIMAL)
    with pytest.raises(ValueError, match="twice"):
        ApprovableType("hr.leave_request", _hook, (days, days))
    with pytest.raises(ValueError, match="twice"):
        ApprovableType("hr.leave_request", _hook, (Fact("amount", FactKind.DECIMAL),))
    approvable = ApprovableType("hr.leave_request", _hook, (days,))
    assert approvable.module_id == "hr"
    assert {"amount", "currency_code", "requester_department_id", "days"} <= set(
        approvable.all_facts
    )


def test_resolvers_are_prefixed_by_their_module_except_the_engines_own() -> None:
    registry = ApprovalRegistry()
    registry.add_resolvers("approvals", ApproverResolver("direct_manager", Empty, _nobody))
    registry.add_resolvers("projects", ApproverResolver("projects.manager", Empty, _nobody))
    for module_id, code in (("projects", "site_lead"), ("hr", "projects.lead")):
        with pytest.raises(ApprovalRegistryError, match="outside module"):
            registry.add_resolvers(module_id, ApproverResolver(code, Empty, _nobody))
    with pytest.raises(ApprovalRegistryError, match="already registered"):
        registry.add_resolvers("approvals", ApproverResolver("direct_manager", Empty, _nobody))
    with pytest.raises(ValueError, match="must be"):
        ApproverResolver("Projects.Manager", Empty, _nobody)


def test_jobs_are_named_by_their_module_and_run_at_most_every_minute() -> None:
    registry = ModuleRegistry()
    job = ScheduledJob("hr.expire_balances", timedelta(hours=1), _job)
    registry.add_scheduled_job("hr", job)
    with pytest.raises(RegistryError, match="outside module"):
        registry.add_scheduled_job("finance", ScheduledJob("hr.other", timedelta(hours=1), _job))
    with pytest.raises(RegistryError, match="already registered"):
        registry.add_scheduled_job("hr", job)
    with pytest.raises(ValueError, match="once a minute"):
        ScheduledJob("hr.hurry", timedelta(seconds=30), _job)
    with pytest.raises(ValueError, match=r"<module>\.<job>"):
        ScheduledJob("expire", timedelta(hours=1), _job)


def test_the_installed_engine_registers_its_resolvers_and_job() -> None:
    registry = build_registry()
    assert set(registry.approvals.resolvers) == {
        "department_head",
        "direct_manager",
        "manager_level",
        "projects.project_manager",
        "role_in_scope",
        "specific_user",
    }
    jobs = {name for name in registry.scheduled_jobs if name.startswith("approvals.")}
    assert jobs == {"approvals.escalate_overdue"}
    assert registry.scheduled_jobs["approvals.escalate_overdue"].every == timedelta(minutes=15)
    # Its own generic requests (D-090), documents (D-092), attendance's requests (D-104), leave
    # (D-107), timesheets (D-109), quotations (D-126), and project budgets (D-137).
    assert set(registry.approvals.types) == {
        "approvals.generic_request",
        "attendance.correction",
        "attendance.overtime_request",
        "contracts.contract",
        "contracts.variation",
        "procurement.purchase_order",
        "procurement.purchase_request",
        "documents.document",
        "leave.request",
        "projects.budget",
        "sales.quotation",
        "timesheets.timesheet",
    }
