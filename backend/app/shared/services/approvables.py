"""What the approval engine needs from the modules whose records it routes (D-089).

See ARCHITECTURE §10.

A module that sends records for approval declares their entity type: the facts a workflow's step
conditions may test, and the hook that applies each outcome to the record in the same transaction:

    LEAVE = ApprovableType(
        "leave.leave_request",
        facts=(Fact("days", FactKind.DECIMAL), Fact("leave_type", FactKind.CHOICE, ("annual",))),
        hook=apply_leave_outcome,
    )
    registry.approvals.add_types("leave", LEAVE)

Its service then calls `approvals.interface.submit(...)` with an `ApprovalSubject`. Every type also
offers the amount, with its currency, and the requester's branch and department (`BUILT_IN_FACTS`).

Modules may also register approver resolvers (`approvers.py`).
"""

import re
import uuid
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.app_links import check_link
from app.shared.services.approvers import BUILT_IN_OWNER, ApproverResolver

ENTITY_TYPE_PATTERN: Final = r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$"
FACT_NAME_PATTERN: Final = r"^[a-z][a-z0-9_]{0,39}$"


class FactKind(StrEnum):
    DECIMAL = "decimal"
    STRING = "string"
    CHOICE = "choice"
    UUID = "uuid"
    BOOLEAN = "boolean"


type FactValue = Decimal | str | bool | uuid.UUID | None


@dataclass(frozen=True, slots=True)
class Fact:
    """A value a step condition may test. `choices` lists a `choice` fact's allowed values."""

    name: str
    kind: FactKind
    choices: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not re.fullmatch(FACT_NAME_PATTERN, self.name):
            msg = f"Fact name {self.name!r} must be snake_case"
            raise ValueError(msg)
        if (self.kind is FactKind.CHOICE) != bool(self.choices):
            msg = f"Fact {self.name!r}: choices go with, and only with, a choice fact"
            raise ValueError(msg)


AMOUNT: Final = "amount"
CURRENCY: Final = "currency_code"
BUILT_IN_FACTS: Final = (
    # Compared only with an amount in the same currency (D-089).
    Fact(AMOUNT, FactKind.DECIMAL),
    Fact(CURRENCY, FactKind.STRING),
    Fact("requester_branch_id", FactKind.UUID),
    Fact("requester_department_id", FactKind.UUID),
)


class Outcome(StrEnum):
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    RETURNED = "returned"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class ApprovalSubject:
    """A record sent for approval, as its module describes it at submission.

    `reference` identifies it to approvers, such as its document number. The amount and the facts
    are a snapshot: conditions test them as they were when it was submitted.
    """

    entity_type: str
    entity_id: uuid.UUID
    organization_id: uuid.UUID
    requester_user_id: uuid.UUID
    reference: str
    # Whoever prepared the record, if not the requester: they can't approve it either (SoD-01).
    prepared_by_user_id: uuid.UUID | None = None
    amount: Decimal | None = None
    currency_code: str | None = None
    facts: Mapping[str, FactValue] = field(default_factory=dict)
    # The request type it was raised as, if the organization configured one: a delegation may be
    # limited to one (D-090).
    request_type_id: uuid.UUID | None = None


@dataclass(frozen=True, slots=True)
class ApprovalOutcome:
    """What the module's hook receives when its record's approval changes status."""

    outcome: Outcome
    entity_type: str
    entity_id: uuid.UUID
    organization_id: uuid.UUID
    workflow_instance_id: uuid.UUID
    # None when the engine itself decided, such as an approval with no applicable step.
    actor_user_id: uuid.UUID | None
    comment: str | None = None


type ApprovalHook = Callable[[AsyncSession, ApprovalOutcome], Awaitable[None]]


@dataclass(frozen=True, slots=True)
class ApprovableType:
    entity_type: str
    hook: ApprovalHook
    facts: tuple[Fact, ...] = ()
    # The app route of a record, which its requester's notifications open (`app_links.py`).
    link: str | None = None

    def __post_init__(self) -> None:
        if not re.fullmatch(ENTITY_TYPE_PATTERN, self.entity_type):
            msg = f"Entity type {self.entity_type!r} must be `<module>.<entity>`"
            raise ValueError(msg)
        check_link(self.link, f"Entity type {self.entity_type!r}")
        names = [fact.name for fact in (*BUILT_IN_FACTS, *self.facts)]
        if len(names) != len(set(names)):
            msg = f"Entity type {self.entity_type!r} declares a fact twice"
            raise ValueError(msg)

    @property
    def module_id(self) -> str:
        return self.entity_type.partition(".")[0]

    @property
    def all_facts(self) -> dict[str, Fact]:
        return {fact.name: fact for fact in (*BUILT_IN_FACTS, *self.facts)}


class ApprovalRegistryError(Exception):
    """A type or resolver was registered twice, or outside its module."""


@dataclass
class ApprovalRegistry:
    types: dict[str, ApprovableType] = field(default_factory=dict)
    resolvers: dict[str, ApproverResolver] = field(default_factory=dict)

    def add_types(self, module_id: str, *types: ApprovableType) -> None:
        for approvable in types:
            if approvable.module_id != module_id:
                msg = f"Entity type {approvable.entity_type!r} is outside module {module_id!r}"
                raise ApprovalRegistryError(msg)
            if approvable.entity_type in self.types:
                msg = f"Entity type {approvable.entity_type!r} is already registered"
                raise ApprovalRegistryError(msg)
            self.types[approvable.entity_type] = approvable

    def add_resolvers(self, module_id: str, *resolvers: ApproverResolver) -> None:
        for resolver in resolvers:
            owner, dot, _ = resolver.code.partition(".")
            if (owner if dot else BUILT_IN_OWNER) != module_id:
                msg = f"Resolver {resolver.code!r} is outside module {module_id!r}"
                raise ApprovalRegistryError(msg)
            if resolver.code in self.resolvers:
                msg = f"Resolver {resolver.code!r} is already registered"
                raise ApprovalRegistryError(msg)
            self.resolvers[resolver.code] = resolver
