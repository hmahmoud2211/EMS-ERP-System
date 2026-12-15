"""Journals: `/journals` (D-095)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.modules.finance.repositories.specs import JOURNAL_SPEC
from app.modules.finance.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageAccounts,
    CanView,
)
from app.modules.finance.schemas.journals import JournalCreate, JournalRead, JournalUpdate
from app.modules.finance.services.journals import JournalService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/journals", tags=TAGS)
list_query = ListQueryDependency(JOURNAL_SPEC)
ITEM = "/{journal_id}"


@router.get("", name="finance_list_journals", openapi_extra=list_query.openapi_extra)
async def list_journals(
    session: DbSession, access: CanView, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[JournalRead]:
    page = await JournalService(session, access).page(query)
    return ListResponse[JournalRead].from_page(page, JournalRead)


@router.get(ITEM, name="finance_get_journal")
async def get_journal(journal_id: uuid.UUID, session: DbSession, access: CanView) -> JournalRead:
    return JournalRead.model_validate(await JournalService(session, access).get(journal_id))


@router.post(
    "",
    name="finance_create_journal",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_journal(
    payload: JournalCreate,
    session: DbSession,
    access: CanManageAccounts,
    request: Request,
    response: Response,
) -> JournalRead:
    journal = await JournalService(session, access).create(payload)
    set_location(request, response, "finance_get_journal", journal_id=journal.id)
    return JournalRead.model_validate(journal)


@router.patch(ITEM, name="finance_update_journal", responses=CONFLICT_RESPONSES)
async def update_journal(
    journal_id: uuid.UUID, payload: JournalUpdate, session: DbSession, access: CanManageAccounts
) -> JournalRead:
    """`409 finance.journal_code_fixed` once an entry has a number with its code."""
    journal = await JournalService(session, access).update(journal_id, payload)
    return JournalRead.model_validate(journal)


@router.post(
    f"{ITEM}/actions/make-default",
    name="finance_make_default_journal",
    responses=CONFLICT_RESPONSES,
)
async def make_default_journal(
    journal_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageAccounts
) -> JournalRead:
    """In place of its type's current default."""
    journal = await JournalService(session, access).make_default(journal_id, payload.version)
    return JournalRead.model_validate(journal)


@router.post(
    f"{ITEM}/actions/activate", name="finance_activate_journal", responses=CONFLICT_RESPONSES
)
async def activate_journal(
    journal_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageAccounts
) -> JournalRead:
    journal = await JournalService(session, access).activate(journal_id, payload.version)
    return JournalRead.model_validate(journal)


@router.post(
    f"{ITEM}/actions/deactivate", name="finance_deactivate_journal", responses=CONFLICT_RESPONSES
)
async def deactivate_journal(
    journal_id: uuid.UUID, payload: ActionRequest, session: DbSession, access: CanManageAccounts
) -> JournalRead:
    """Never a default one: `409 finance.default_journal`."""
    journal = await JournalService(session, access).deactivate(journal_id, payload.version)
    return JournalRead.model_validate(journal)


@router.delete(
    ITEM,
    name="finance_delete_journal",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(409),
)
async def delete_journal(
    journal_id: uuid.UUID, session: DbSession, access: CanManageAccounts
) -> None:
    """Only one without entries, and never a default one."""
    await JournalService(session, access).delete(journal_id)
