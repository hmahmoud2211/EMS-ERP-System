"""Whom an order is for, and where it goes: checked when it is made and changed (D-169)."""

import uuid
from collections.abc import Mapping
from typing import Any

from app.core.exceptions import FieldErrorCode
from app.modules.inventory.interface import check_warehouse
from app.modules.procurement.models import PurchaseOrder, SupplierContact
from app.modules.procurement.services.desk import invalid
from app.modules.procurement.services.order_desk import OrderDesk
from app.modules.procurement.services.rfq_suppliers import ensure_usable
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import ReferenceCheck, found
from app.shared.services.scope import DataScope, OrgScope


async def check_supplier(desk: OrderDesk, supplier_id: uuid.UUID) -> None:
    suppliers = await desk.sourcing.suppliers.among({supplier_id}, share=True)
    references = ReferenceCheck()
    supplier = references.check("supplier_id", suppliers.get(supplier_id))
    references.raise_if_any()
    ensure_usable(found(supplier))


async def check_delivery(desk: OrderDesk, order: PurchaseOrder, given: Mapping[str, Any]) -> None:
    if given.get("contact_id") is not None:
        with desk.session.no_autoflush:
            contacts = RecordRepository(desk.session, SupplierContact, order.organization_id)
            contact = await contacts.get(given["contact_id"])
        if contact is None or contact.supplier_id != order.supplier_id:
            raise invalid("contact_id")
        if not contact.active:
            raise invalid("contact_id", FieldErrorCode.INACTIVE_REFERENCE)
    if given.get("warehouse_id") is not None:
        scope = OrgScope(order.organization_id, DataScope.ORGANIZATION)
        with desk.session.no_autoflush:
            await check_warehouse(desk.session, scope, "warehouse_id", given["warehouse_id"])
