"""Checks a draft's steps before they are saved (D-089). Every problem is reported at once.

- the resolver is registered, its configuration validates, and its own check passes (a role that
  exists, an account that can approve);
- the condition fits the workflow's entity type (`conditions.problems`);
- an escalation has an SLA, every step has a name, and the steps of a stage agree on the mode.
"""

from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.modules.approvals.enums import EscalationAction
from app.modules.approvals.models import WorkflowDefinition
from app.modules.approvals.schemas.workflows import StepWrite
from app.modules.approvals.services.conditions import problems
from app.shared.registries import ModuleRegistry


class StepChecker:
    def __init__(
        self, session: AsyncSession, registry: ModuleRegistry, definition: WorkflowDefinition
    ) -> None:
        self.session = session
        self.registry = registry
        self.definition = definition
        self.details: list[ErrorDetail] = []

    def _problem(
        self, field: str, code: FieldErrorCode, key: str | None = None, **params: Any
    ) -> None:
        message_key = f"errors.approvals.{key}" if key else None
        self.details.append(field_detail(field, code, params, message_key=message_key))

    async def check(self, steps: list[StepWrite]) -> list[dict[str, Any]]:
        """Each step's normalized resolver configuration; `422 validation_error` on any problem."""
        configs = [
            await self._check_step(f"steps.{index}", step) for index, step in enumerate(steps)
        ]
        modes: dict[int, set[str]] = {}
        for step in steps:
            modes.setdefault(step.step_order, set()).add(step.parallel_mode)
        for index, step in enumerate(steps):
            if len(modes[step.step_order]) > 1:
                field = f"steps.{index}.parallel_mode"
                self._problem(field, FieldErrorCode.INVALID_CHOICE, "stage_mode_mismatch")
        if self.details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=self.details)
        return [config for config in configs if config is not None]

    async def _check_step(self, prefix: str, step: StepWrite) -> dict[str, Any] | None:
        if step.name_en is None and step.name_ar is None:
            for name in ("name_en", "name_ar"):
                self._problem(f"{prefix}.{name}", FieldErrorCode.REQUIRED)
        if step.escalation_action != EscalationAction.NONE and step.sla_hours is None:
            self._problem(f"{prefix}.sla_hours", FieldErrorCode.REQUIRED, "escalation_needs_sla")
        approvable = self.registry.approvals.types.get(self.definition.entity_type)
        if step.condition is not None and approvable is not None:
            for problem in problems(step.condition, approvable.all_facts):
                field = f"{prefix}.condition.{problem.path}".rstrip(".")
                self.details.append(
                    field_detail(
                        field, problem.code, problem.params, message_key=problem.message_key
                    )
                )
        return await self._check_resolver(prefix, step)

    async def _check_resolver(self, prefix: str, step: StepWrite) -> dict[str, Any] | None:
        resolver = self.registry.approvals.resolvers.get(step.resolver_type)
        if resolver is None:
            field = f"{prefix}.resolver_type"
            self._problem(field, FieldErrorCode.INVALID_CHOICE, "unknown_resolver")
            return None
        field = f"{prefix}.resolver_config"
        try:
            config: BaseModel = resolver.config.model_validate(step.resolver_config)
        except ValidationError:
            self._problem(field, FieldErrorCode.INVALID_FORMAT, "resolver_config")
            return None
        problem = await resolver.check(self.session, self.definition.organization_id, config)
        if problem is not None:
            self.details.append(
                field_detail(field, FieldErrorCode.INVALID_REFERENCE, message_key=problem)
            )
            return None
        return config.model_dump(mode="json")
