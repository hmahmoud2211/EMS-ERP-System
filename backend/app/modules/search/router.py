"""Global search: `GET /search` (D-094)."""

from typing import Annotated, Any, Final

from fastapi import APIRouter, Depends, Query, Request

from app.core.database import DbSession
from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import Member, require_membership
from app.modules.search.schemas import SearchResults
from app.modules.search.service import SearchService
from app.shared.registries import get_registry
from app.shared.services.configuration import ConfigurationDependency
from app.shared.services.query import MAX_SEARCH_LENGTH, MIN_SEARCH_LENGTH

MODULE_ID: Final = "search"
MAX_RESULTS: Final = 50
TAGS: list[str | Any] = ["search"]

router = APIRouter(prefix="/search", tags=TAGS)


async def _service(
    session: DbSession,
    caller: Annotated[Member, Depends(require_membership(MODULE_ID))],
    request: Request,
    configuration: ConfigurationDependency,
) -> SearchService:
    current = await configuration.for_organization(session, caller.organization_id)
    return SearchService(session, get_registry(request.app), caller, current)


def _term(
    q: Annotated[
        str,
        Query(
            min_length=MIN_SEARCH_LENGTH,
            max_length=MAX_SEARCH_LENGTH,
            description="Words, or parts of them, that a record must all have",
        ),
    ],
) -> str:
    term = q.strip()
    if len(term) < MIN_SEARCH_LENGTH:
        params = {"min_length": MIN_SEARCH_LENGTH}
        detail = field_detail("q", FieldErrorCode.TOO_SHORT, params)
        raise AppError(ErrorCode.INVALID_QUERY_PARAMETER, details=[detail])
    return term


@router.get("", name="search_list_matches")
async def search(
    service: Annotated[SearchService, Depends(_service)],
    term: Annotated[str, Depends(_term)],
    entity_type: Annotated[
        list[str] | None,
        Query(description="Only these types, such as `documents.document`"),
    ] = None,
    limit: Annotated[int, Query(ge=1, le=MAX_RESULTS)] = 20,
) -> SearchResults:
    """Finds only what the caller may open in each module, in the modules that are on."""
    return await service.search(term, entity_type or [], limit)
