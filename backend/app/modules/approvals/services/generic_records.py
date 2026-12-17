"""Generic requests, for a module that goes on with one once it is approved (D-111), such as the
department that does what was asked. Who may ask is that module's to decide."""

import uuid
from collections.abc import Collection
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.models import GENERIC_REQUEST
from app.modules.approvals.repositories.requests import RequestRepository
from app.modules.approvals.schemas.generic_requests import GenericRequestDetail
from app.modules.approvals.schemas.request_types import RequestTypeSummary
from app.modules.approvals.services.request_views import RequestViews


@dataclass(frozen=True)
class SentRequest:
    id: uuid.UUID
    number: str
    request_type_id: uuid.UUID
    requester_user_id: uuid.UUID


async def sent_request(
    session: AsyncSession, organization_id: uuid.UUID, request_id: uuid.UUID
) -> SentRequest | None:
    """None for one that was never sent."""
    record = await RequestRepository(session, organization_id).generic_request(request_id)
    if record is None or record.number is None:
        return None
    return SentRequest(record.id, record.number, record.request_type_id, record.requester_user_id)


async def request_contents(
    session: AsyncSession, organization_id: uuid.UUID, request_id: uuid.UUID
) -> GenericRequestDetail | None:
    """The request as it was filled in, with its form and its files."""
    record = await RequestRepository(session, organization_id).generic_request(request_id)
    return None if record is None else await RequestViews(session, organization_id).detail(record)


async def generic_types(
    session: AsyncSession, organization_id: uuid.UUID, type_ids: Collection[uuid.UUID]
) -> dict[uuid.UUID, RequestTypeSummary]:
    """The request types among these that are raised with a form, whether or not they still are."""
    types = await RequestRepository(session, organization_id).types_by_id(type_ids)
    return {
        type_id: RequestTypeSummary.model_validate(record)
        for type_id, record in types.items()
        if record.entity_type == GENERIC_REQUEST
    }
