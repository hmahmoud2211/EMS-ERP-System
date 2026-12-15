"""Journal entries: `/journal-entries` (D-095)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.modules.finance.repositories.specs import ENTRY_SPEC
from app.modules.finance.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanCreateEntries,
    CanPostEntries,
    CanReverseEntries,
    CanViewEntries,
)
from app.modules.finance.schemas.entries import (
    JournalEntryCreate,
    JournalEntryListItem,
    JournalEntryRead,
    JournalEntryReverse,
    JournalEntryUpdate,
)
from app.modules.finance.services.drafts import DraftService
from app.modules.finance.services.entry_views import EntryViews
from app.modules.finance.services.ledger import LedgerService
from app.shared.http import set_location
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/journal-entries", tags=TAGS)
list_query = ListQueryDependency(ENTRY_SPEC)
ITEM = "/{journal_entry_id}"


@router.get("", name="finance_list_journal_entries", openapi_extra=list_query.openapi_extra)
async def list_journal_entries(
    session: DbSession, access: CanViewEntries, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[JournalEntryListItem]:
    page = await DraftService(session, access).page(query)
    return listed(page, await EntryViews(session, access).list_items(page.items))


@router.get(ITEM, name="finance_get_journal_entry")
async def get_journal_entry(
    journal_entry_id: uuid.UUID, session: DbSession, access: CanViewEntries
) -> JournalEntryRead:
    entry = await DraftService(session, access).get(journal_entry_id)
    return await EntryViews(session, access).read(entry)


@router.post(
    "",
    name="finance_create_journal_entry",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_journal_entry(
    payload: JournalEntryCreate,
    session: DbSession,
    access: CanCreateEntries,
    request: Request,
    response: Response,
) -> JournalEntryRead:
    """A draft, which the caller prepares. It needn't balance until it is posted."""
    entry = await DraftService(session, access).create(payload)
    set_location(request, response, "finance_get_journal_entry", journal_entry_id=entry.id)
    return await EntryViews(session, access).read(entry)


@router.patch(ITEM, name="finance_update_journal_entry", responses=CONFLICT_RESPONSES)
async def update_journal_entry(
    journal_entry_id: uuid.UUID,
    payload: JournalEntryUpdate,
    session: DbSession,
    access: CanCreateEntries,
) -> JournalEntryRead:
    """A draft, by whoever prepared it."""
    entry = await DraftService(session, access).update(journal_entry_id, payload)
    return await EntryViews(session, access).read(entry)


@router.delete(
    ITEM,
    name="finance_delete_journal_entry",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(409),
)
async def delete_journal_entry(
    journal_entry_id: uuid.UUID, session: DbSession, access: CanCreateEntries
) -> None:
    """Only a draft. A posted entry is reversed instead."""
    await DraftService(session, access).delete(journal_entry_id)


@router.post(
    f"{ITEM}/actions/post", name="finance_post_journal_entry", responses=CONFLICT_RESPONSES
)
async def post_journal_entry(
    journal_entry_id: uuid.UUID,
    payload: ActionRequest,
    session: DbSession,
    access: CanPostEntries,
) -> JournalEntryRead:
    """Numbers it and puts it in the ledger, for good. `403 finance.dual_control` for whoever
    prepared it, unless its total is within the organization's dual-control amount."""
    entry = await LedgerService(session, access).post(journal_entry_id, payload.version)
    return await EntryViews(session, access).read(entry)


@router.post(
    f"{ITEM}/actions/reverse",
    name="finance_reverse_journal_entry",
    responses=CONFLICT_RESPONSES,
)
async def reverse_journal_entry(
    journal_entry_id: uuid.UUID,
    payload: JournalEntryReverse,
    session: DbSession,
    access: CanReverseEntries,
) -> JournalEntryRead:
    """Posts the entry that undoes it, and returns that one. `409 finance.has_source` for an entry
    that another module's document made: correct the document."""
    reversal = await LedgerService(session, access).reverse(journal_entry_id, payload)
    return await EntryViews(session, access).read(reversal)
