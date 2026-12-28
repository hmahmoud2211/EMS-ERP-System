"""Kernel extension registries (ARCHITECTURE §6.3).

Each module adds its extensions in `register(registry)`, so lower layers never import higher ones.
Registries hold code only. Database configuration may select registered entries but never adds
behaviour. Further registries (dashboard widgets, ...) come with their consumers.
"""

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

from fastapi import APIRouter, FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.services.approvables import ApprovalRegistry
from app.shared.services.files.registry import FileRegistry
from app.shared.services.jobs import ScheduledJob
from app.shared.services.linked_records import LinkRegistry
from app.shared.services.notification_types import (
    NotificationRegistry,
    NotificationSink,
    NotificationType,
)
from app.shared.services.numbering import NumberingRegistry
from app.shared.services.outbox import EventRegistry
from app.shared.services.postings import PostingRegistry
from app.shared.services.record_sources import PurchaseSource, SourceRegistry, StockSource
from app.shared.services.search import SearchRegistry

if TYPE_CHECKING:
    from app.core.permissions import PermissionDefinition, PermissionResolver
    from app.core.resources import AppResources
    from app.core.security import Authenticator, SessionRevoker, TokenVerifier
    from app.shared.services.account_policy import SecurityPolicies
    from app.shared.services.configuration import ConfigurationReader, FeatureFlagDefinition
    from app.shared.services.membership import MembershipQuery
    from app.shared.services.placement import PlacementProvider
    from app.shared.services.project_reach import ProjectReach, ProjectStanding
    from app.shared.services.usage import UsageCheck

type ReadinessCheck = Callable[[AppResources], Awaitable[None]]
# Adds what a new organization starts with, in the transaction that creates it.
type OrganizationSetup = Callable[[AsyncSession, uuid.UUID], Awaitable[None]]


class RegistryError(Exception):
    """A module registered something twice, or registered it incorrectly."""


@dataclass
class ModuleRegistry:
    # The installed modules, in the order they registered.
    modules: list[str] = field(default_factory=list)
    routers: list[APIRouter] = field(default_factory=list)
    readiness_checks: dict[str, ReadinessCheck] = field(default_factory=dict)
    permissions: dict[str, PermissionDefinition] = field(default_factory=dict)
    # Set by `auth` and `access`. While unset, protected routes fail closed.
    authenticator: Authenticator | None = None
    permission_resolver: PermissionResolver | None = None
    # Set by `auth`: checks an access token that arrives in a message, as on a WebSocket (D-091).
    token_verifier: TokenVerifier | None = None
    # Set by `auth`: ends a user's sessions on suspension or a password change.
    session_revoker: SessionRevoker | None = None
    # `<module>.<resource>` -> checks that records of higher modules still depend on a record.
    usage_checks: dict[str, list[UsageCheck]] = field(default_factory=dict)
    # Set by `employees`: the caller's placement, for the data scopes (D-072).
    placement_provider: PlacementProvider | None = None
    # Set by `projects`: the projects somebody works on, for the `project` scope (D-135).
    project_reach: ProjectReach | None = None
    # Set with it: whether a role can be assigned over a project (D-139).
    project_standing: ProjectStanding | None = None
    # Added by `employees` and `access`: who belongs to which organization (D-072).
    membership_queries: list[MembershipQuery] = field(default_factory=list)
    # Declared by each module, with their defaults (D-074).
    feature_flags: dict[str, FeatureFlagDefinition] = field(default_factory=dict)
    # Set by `settings`: the deployment's and each organization's flags and module switches, and
    # their security policies. While unset, the defaults apply.
    configuration_reader: ConfigurationReader | None = None
    security_policies: SecurityPolicies | None = None
    # Each module's event types, and the handlers the outbox dispatcher calls (D-087).
    events: EventRegistry = field(default_factory=EventRegistry)
    # Each module's numbered document types, with their default formats (D-088).
    numbering: NumberingRegistry = field(default_factory=NumberingRegistry)
    # Each module's kinds of ledger postings (D-095).
    postings: PostingRegistry = field(default_factory=PostingRegistry)
    # Each module's approvable entity types and approver resolvers (D-089).
    approvals: ApprovalRegistry = field(default_factory=ApprovalRegistry)
    # Each module's beat jobs, by name (D-089).
    scheduled_jobs: dict[str, ScheduledJob] = field(default_factory=dict)
    # Each module's notification types, and the sink `notifications` sets (D-091).
    notifications: NotificationRegistry = field(default_factory=NotificationRegistry)
    # What uploads are for, and who may read each record type's files (D-092).
    files: FileRegistry = field(default_factory=FileRegistry)
    # Each module's record types that global search finds (D-094).
    search: SearchRegistry = field(default_factory=SearchRegistry)
    # The record types that library documents can be linked to (D-125).
    document_links: LinkRegistry = field(default_factory=LinkRegistry)
    # The record types that stock can be kept for (D-163).
    stock_sources: SourceRegistry[StockSource] = field(default_factory=SourceRegistry)
    # The record types that something can be purchased for, with their budgets (D-167).
    purchase_sources: SourceRegistry[PurchaseSource] = field(default_factory=SourceRegistry)
    # What modules give a new organization, such as a sales pipeline to start from (D-122).
    organization_setups: list[OrganizationSetup] = field(default_factory=list)

    def add_router(self, router: APIRouter) -> None:
        if router in self.routers:
            msg = "Router is already registered"
            raise RegistryError(msg)
        self.routers.append(router)

    def add_readiness_check(self, name: str, check: ReadinessCheck) -> None:
        """Adds a dependency probe to /health/ready (API_CONVENTIONS §19)."""
        if name in self.readiness_checks:
            msg = f"Readiness check {name!r} is already registered"
            raise RegistryError(msg)
        self.readiness_checks[name] = check

    def add_organization_setup(self, setup: OrganizationSetup) -> None:
        if setup in self.organization_setups:
            msg = "Organization setup is already registered"
            raise RegistryError(msg)
        self.organization_setups.append(setup)

    def add_permissions(self, module_id: str, *definitions: PermissionDefinition) -> None:
        """Declares a module's permissions. Each code must start with the module id."""
        for definition in definitions:
            if not definition.code.startswith(f"{module_id}."):
                msg = f"Permission {definition.code!r} is outside module {module_id!r}"
                raise RegistryError(msg)
            if definition.code in self.permissions:
                msg = f"Permission {definition.code!r} is already registered"
                raise RegistryError(msg)
            self.permissions[definition.code] = definition

    def add_feature_flags(self, module_id: str, *definitions: FeatureFlagDefinition) -> None:
        """Declares a module's flags: `module.<id>` gates the module; the others start with its
        id."""
        for definition in definitions:
            key = definition.key
            if key != f"module.{module_id}" and not key.startswith(f"{module_id}."):
                msg = f"Feature flag {key!r} is outside module {module_id!r}"
                raise RegistryError(msg)
            if key in self.feature_flags:
                msg = f"Feature flag {key!r} is already registered"
                raise RegistryError(msg)
            self.feature_flags[key] = definition

    def add_scheduled_job(self, module_id: str, job: ScheduledJob) -> None:
        if job.module_id != module_id:
            msg = f"Job {job.name!r} is outside module {module_id!r}"
            raise RegistryError(msg)
        if job.name in self.scheduled_jobs:
            msg = f"Job {job.name!r} is already registered"
            raise RegistryError(msg)
        self.scheduled_jobs[job.name] = job

    def add_notification_types(self, module_id: str, *types: NotificationType[Any]) -> None:
        """Declares a module's notification types, and subscribes to the events that raise them."""
        for event_type in self.notifications.add_types(module_id, *types):
            self.events.add_handler(event_type, self.notifications.handle)

    def set_notification_sink(self, sink: NotificationSink) -> None:
        if self.notifications.sink is not None:
            msg = "A notification sink is already registered"
            raise RegistryError(msg)
        self.notifications.sink = sink

    def add_usage_check(self, target: str, check: UsageCheck) -> None:
        """Registers a check that `target` records (`<module>.<resource>`) are still in use."""
        checks = self.usage_checks.setdefault(target, [])
        if check in checks:
            msg = f"Usage check for {target!r} is already registered"
            raise RegistryError(msg)
        checks.append(check)

    def set_placement_provider(self, provider: PlacementProvider) -> None:
        if self.placement_provider is not None:
            msg = "A placement provider is already registered"
            raise RegistryError(msg)
        self.placement_provider = provider

    def set_project_reach(self, reach: ProjectReach, standing: ProjectStanding) -> None:
        if self.project_reach is not None:
            msg = "A project reach is already registered"
            raise RegistryError(msg)
        self.project_reach = reach
        self.project_standing = standing

    def add_membership_query(self, query: MembershipQuery) -> None:
        if query in self.membership_queries:
            msg = "Membership query is already registered"
            raise RegistryError(msg)
        self.membership_queries.append(query)

    def set_configuration_reader(self, reader: ConfigurationReader) -> None:
        if self.configuration_reader is not None:
            msg = "A configuration reader is already registered"
            raise RegistryError(msg)
        self.configuration_reader = reader

    def set_security_policies(self, policies: SecurityPolicies) -> None:
        if self.security_policies is not None:
            msg = "Security policies are already registered"
            raise RegistryError(msg)
        self.security_policies = policies

    def set_session_revoker(self, revoker: SessionRevoker) -> None:
        if self.session_revoker is not None:
            msg = "A session revoker is already registered"
            raise RegistryError(msg)
        self.session_revoker = revoker

    def set_authenticator(self, authenticator: Authenticator) -> None:
        if self.authenticator is not None:
            msg = "An authenticator is already registered"
            raise RegistryError(msg)
        self.authenticator = authenticator

    def set_token_verifier(self, verifier: TokenVerifier) -> None:
        if self.token_verifier is not None:
            msg = "A token verifier is already registered"
            raise RegistryError(msg)
        self.token_verifier = verifier

    def set_permission_resolver(self, resolver: PermissionResolver) -> None:
        if self.permission_resolver is not None:
            msg = "A permission resolver is already registered"
            raise RegistryError(msg)
        self.permission_resolver = resolver


def get_registry(app: FastAPI) -> ModuleRegistry:
    registry: ModuleRegistry = app.state.registry
    return registry
