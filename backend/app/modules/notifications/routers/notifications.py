"""The caller's notifications in the active organization: `/notifications` (D-091)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.core.database import DbSession
from app.modules.notifications.repositories.notifications import NOTIFICATION_SPEC
from app.modules.notifications.routers.common import TAGS, Own
from app.modules.notifications.schemas.notifications import (
    NotificationRead,
    ReadAllResult,
    UnreadCount,
)
from app.modules.notifications.services.inbox import InboxService
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/notifications", tags=TAGS)
list_query = ListQueryDependency(NOTIFICATION_SPEC)


def _inbox(session: DbSession, member: Own, request: Request) -> InboxService:
    return InboxService(session, member, get_registry(request.app).notifications)


Inbox = Annotated[InboxService, Depends(_inbox)]


@router.get("", name="notifications_list_notifications", openapi_extra=list_query.openapi_extra)
async def list_notifications(
    inbox: Inbox, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[NotificationRead]:
    """Newest first. `read_at__isnull=true` lists the unread ones; after a reconnect, the app asks
    for `created_at__gt` its newest (API_CONVENTIONS §14)."""
    return ListResponse[NotificationRead].from_page(await inbox.page(query), NotificationRead)


@router.get("/unread-count", name="notifications_get_unread_count")
async def unread_count(inbox: Inbox) -> UnreadCount:
    return UnreadCount(unread=await inbox.unread())


@router.post("/actions/read-all", name="notifications_mark_all_read")
async def read_all(inbox: Inbox) -> ReadAllResult:
    return ReadAllResult(marked=await inbox.mark_all_read())


@router.post("/{notification_id}/actions/read", name="notifications_mark_read")
async def read(notification_id: uuid.UUID, inbox: Inbox) -> NotificationRead:
    return await inbox.mark_read(notification_id)
