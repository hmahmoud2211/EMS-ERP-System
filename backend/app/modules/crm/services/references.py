"""Checks of what a record of the CRM refers to: `422` for the field that names something wrong."""

import uuid
from collections.abc import Mapping
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.modules.crm.models import CatalogEntry, Customer, CustomerContact
from app.modules.crm.services.access import CrmDesk
from app.modules.organizations.interface import RecordStatus
from app.shared.repositories.records import RecordRepository
from app.shared.repositories.reference import get_currency


def invalid(field: str, code: FieldErrorCode = FieldErrorCode.INVALID_REFERENCE) -> AppError:
    return AppError(ErrorCode.VALIDATION_ERROR, details=[field_detail(field, code)])


async def check_choice(
    session: AsyncSession,
    organization_id: uuid.UUID,
    model: type[CatalogEntry],
    field: str,
    entry_id: uuid.UUID | None,
) -> None:
    """An entry in use of one of the organization's lists, or nothing."""
    if entry_id is None:
        return
    entry = await RecordRepository(session, model, organization_id).get(entry_id)
    if entry is None:
        raise invalid(field)
    if not entry.active:
        raise invalid(field, FieldErrorCode.INACTIVE_REFERENCE)


async def check_currency(session: AsyncSession, code: str | None) -> None:
    if code is None:
        return
    currency = await get_currency(session, code)
    if currency is None:
        raise invalid("currency_code")
    if not currency.is_active:
        raise invalid("currency_code", FieldErrorCode.INACTIVE_REFERENCE)


def check_value(values: Mapping[str, Any]) -> None:
    """An estimated value comes with its currency: neither is guessed from the other."""
    pair = ("estimated_value", "currency_code")
    missing = [name for name in pair if values[name] is None]
    if len(missing) == 1:
        raise invalid(missing[0], FieldErrorCode.REQUIRED)


async def chosen_customer(
    desk: CrmDesk, customer_id: uuid.UUID, field: str = "customer_id"
) -> Customer:
    """One in use that the caller sees. Locked, so it can't go out of use meanwhile."""
    if await desk.customers.seen(customer_id) is None:
        raise invalid(field)
    customer = await desk.customers.repository.get(customer_id, lock=True)
    if customer is None:
        raise invalid(field)
    if customer.status != RecordStatus.ACTIVE:
        raise invalid(field, FieldErrorCode.INACTIVE_REFERENCE)
    return customer


async def check_contact(
    desk: CrmDesk, customer_id: uuid.UUID | None, contact_id: uuid.UUID | None
) -> None:
    """Somebody who still works at the customer, or nobody."""
    if contact_id is None:
        return
    contacts = RecordRepository(desk.session, CustomerContact, desk.organization_id)
    contact = await contacts.get(contact_id)
    if contact is None or contact.customer_id != customer_id:
        raise invalid("contact_id")
    if not contact.active:
        raise invalid("contact_id", FieldErrorCode.INACTIVE_REFERENCE)
