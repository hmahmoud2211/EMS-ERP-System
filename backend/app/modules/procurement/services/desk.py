"""The caller among the organization's suppliers (D-166): who reads and who changes them.

Suppliers are the whole organization's. `procurement.view` at any scope reads them; everything else
needs an organization-wide grant. Changes to what belongs to one supplier wait for each other on
the supplier's row, so a rule across them holds.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext, Caller
from app.modules.procurement.models import Supplier
from app.modules.procurement.repositories.suppliers import SupplierRepository
from app.shared.services.records import ReferenceCheck, found, organization_wide_scope
from app.shared.services.scope import OrgScope
from app.shared.services.versioning import ensure_version


class SupplierDesk:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        self.session = session
        self.access = access
        self.organization_id = access.organization_id
        self.user_id = access.principal.user_id
        self.suppliers = SupplierRepository(session, access.organization_id)

    async def to_read(self, supplier_id: uuid.UUID) -> Supplier:
        return found(await self.suppliers.get(supplier_id))

    async def to_change(self, supplier_id: uuid.UUID, version: int | None = None) -> Supplier:
        organization_wide_scope(self.access)
        supplier = found(await self.suppliers.get(supplier_id, lock=True))
        if version is not None:
            ensure_version(supplier.version, version)
        return supplier

    async def named(self, supplier_id: uuid.UUID) -> Supplier:
        """One in use that a request names, locked, or `422` for `supplier_id`."""
        organization_wide_scope(self.access)
        references = ReferenceCheck()
        supplier = references.check("supplier_id", await self.suppliers.get(supplier_id, lock=True))
        references.raise_if_any()
        return found(supplier)


async def may(caller: Caller, permission: str) -> bool:
    """A narrower grant than the organization's reads suppliers, and does nothing else."""
    grant = await caller.grant_for(permission)
    return grant is not None and OrgScope(caller.organization_id, grant.scope).is_organization_wide


def invalid(field: str, code: FieldErrorCode = FieldErrorCode.INVALID_REFERENCE) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code)])
