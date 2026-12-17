"""Companies and legal entities of the EMS group (D-013).

Creating an organization, changing the group structure (`parent_organization_id`), and changing
an organization's status act across organizations, so they need a group-wide grant (`all` scope).
Other updates need an organization-wide `organizations.update` in the organization itself. A
narrower `organizations.view` shows the active organization only (D-072). The base currency is
fixed at creation, because changing it would invalidate the ledger (ACCOUNTING_RULES).
"""

import uuid
from collections.abc import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.organizations import usage
from app.modules.organizations.enums import RecordStatus
from app.modules.organizations.exceptions import OrganizationsError, organizations_error
from app.modules.organizations.models import Organization
from app.modules.organizations.repositories import organizations as repository
from app.modules.organizations.schemas.organizations import OrganizationCreate, OrganizationUpdate
from app.shared.registries import OrganizationSetup
from app.shared.repositories.reference import get_currency
from app.shared.services.integrity import guarded_write
from app.shared.services.query import ListQuery, Page
from app.shared.services.records import (
    ReferenceCheck,
    apply,
    change_status,
    ensure_named,
    found,
    merged,
    record_scope,
)
from app.shared.services.usage import UsageChecks
from app.shared.services.versioning import ensure_version

CONSTRAINTS = {
    "uq_organizations_code": "code",
    "fk_organizations_country_code_countries": "country_code",
    "fk_organizations_base_currency_code_currencies": "base_currency_code",
    "fk_organizations_parent_organization_id_organizations": "parent_organization_id",
}
NAMES = ("legal_name_en", "legal_name_ar")


class OrganizationService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.scope = record_scope(access)

    async def page(self, query: ListQuery) -> Page[Organization]:
        return await repository.page(self.session, self.scope, query)

    async def get(self, organization_id: uuid.UUID) -> Organization:
        return found(await repository.get(self.session, self.scope, organization_id))

    async def create(
        self, payload: OrganizationCreate, setups: Sequence[OrganizationSetup] = ()
    ) -> Organization:
        """`setups` are the registry's: what other modules give a new organization."""
        self._require_group_scope()
        values = payload.model_dump()
        ensure_named(values, *NAMES)
        await self._check_currency(values["base_currency_code"])
        await self._check_parent(None, values["parent_organization_id"])
        organization = Organization(**values)
        async with guarded_write(self.session, CONSTRAINTS):
            self.session.add(organization)
        for set_up in setups:
            await set_up(self.session, organization.id)
        return await self._committed(organization.id)

    async def update(self, organization_id: uuid.UUID, payload: OrganizationUpdate) -> Organization:
        organization = await self.get(organization_id)
        ensure_version(organization.version, payload.version)
        changes = payload.changes()
        parent_id = changes.get("parent_organization_id", organization.parent_organization_id)
        if parent_id != organization.parent_organization_id:
            self._require_group_scope()
            await self._check_parent(organization.id, parent_id)
        ensure_named(merged(organization, changes, *NAMES), *NAMES)
        async with guarded_write(self.session, CONSTRAINTS):
            apply(organization, changes)
        return await self._committed(organization.id)

    async def activate(self, organization_id: uuid.UUID, version: int) -> Organization:
        """Mirrors the department tree: a child can't be active under an inactive parent."""
        self._require_group_scope()
        organization = await self.get(organization_id)
        blocker = None
        parent = organization.parent_organization
        if parent is not None and parent.status != RecordStatus.ACTIVE:
            blocker = organizations_error(OrganizationsError.PARENT_INACTIVE)
        return await self._change_status(organization, RecordStatus.ACTIVE, version, blocker)

    async def deactivate(
        self, organization_id: uuid.UUID, version: int, checks: UsageChecks
    ) -> Organization:
        """Refused while it has active child organizations or records of other modules in use."""
        self._require_group_scope()
        organization = await self.get(organization_id)
        blocker = None
        if await repository.has_active_children(self.session, organization.id) or (
            await checks.in_use(self.session, usage.ORGANIZATION, organization.id, organization.id)
        ):
            blocker = organizations_error(OrganizationsError.ACTIVE_DEPENDENTS)
        return await self._change_status(organization, RecordStatus.INACTIVE, version, blocker)

    async def _change_status(
        self,
        organization: Organization,
        target: RecordStatus,
        version: int,
        blocker: AppError | None,
    ) -> Organization:
        async with guarded_write(self.session, CONSTRAINTS):
            change_status(organization, target, version, blocker)
        return await self._committed(organization.id)

    def _require_group_scope(self) -> None:
        if not self.scope.spans_all_organizations:
            raise AppError(ErrorCode.PERMISSION_DENIED)

    async def _check_currency(self, code: str) -> None:
        currency = await get_currency(self.session, code)
        if currency is None or not currency.is_active:
            problem = FieldErrorCode.INVALID_REFERENCE
            if currency is not None:
                problem = FieldErrorCode.INACTIVE_REFERENCE
            detail = field_detail("base_currency_code", problem)
            raise AppError(ErrorCode.VALIDATION_ERROR, details=[detail])

    async def _check_parent(
        self, organization_id: uuid.UUID | None, parent_id: uuid.UUID | None
    ) -> None:
        if parent_id is None:
            return
        checks = ReferenceCheck()
        checks.check(
            "parent_organization_id", await repository.get(self.session, self.scope, parent_id)
        )
        checks.raise_if_any()
        if organization_id is not None and (
            parent_id == organization_id
            or organization_id in await repository.ancestor_ids(self.session, parent_id)
        ):
            raise organizations_error(OrganizationsError.HIERARCHY_CYCLE)

    async def _committed(self, organization_id: uuid.UUID) -> Organization:
        await self.session.commit()
        return await self.get(organization_id)
