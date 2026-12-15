"""Generic requests in global search (D-094): the caller's own, by number.

Someone else's is found through its approval, in the inbox: the request itself looks missing to
everyone but its requester (D-090).
"""

from collections.abc import Sequence
from typing import Final

from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import Caller
from app.modules.approvals.models import GENERIC_REQUEST, GenericRequest
from app.modules.approvals.permissions import REQUESTS_CREATE
from app.modules.approvals.repositories.requests import RequestRepository
from app.shared.registries import ModuleRegistry
from app.shared.services.search import Found, SearchSource


async def _own(
    session: AsyncSession, _: ModuleRegistry, caller: Caller
) -> Select[GenericRequest] | None:
    if await caller.grant_for(REQUESTS_CREATE) is None:
        return None
    repository = RequestRepository(session, caller.organization_id)
    return repository.requests_of(caller.principal.user_id)


async def _describe(session: AsyncSession, requests: Sequence[GenericRequest]) -> list[Found]:
    """What was asked for, over its number."""
    if not requests:
        return []
    repository = RequestRepository(session, requests[0].organization_id)
    types = await repository.types_by_id({request.request_type_id for request in requests})
    found = []
    for request in requests:
        kind = types[request.request_type_id]
        found.append(Found(kind.name_en, kind.name_ar, request.number, request.number))
    return found


GENERIC_REQUESTS: Final = SearchSource(
    GENERIC_REQUEST,
    "/requests/{id}",
    GenericRequest.id,
    GenericRequest.search_text,
    _own,
    _describe,
)
