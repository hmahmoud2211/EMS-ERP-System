"""Announcements: `/announcements` (D-111). `services/access` says who reads and writes which."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.modules.communication.models import Announcement
from app.modules.communication.repositories.specs import MANAGED_SPEC, READ_SPEC
from app.modules.communication.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanPublish,
    CanView,
    Now,
)
from app.modules.communication.schemas.announcements import (
    AnnouncementCreate,
    AnnouncementListItem,
    AnnouncementRead,
    AnnouncementUpdate,
)
from app.modules.communication.services import views
from app.modules.communication.services.announcements import AnnouncementService
from app.shared.http import set_location
from app.shared.registries import get_registry
from app.shared.schemas.base import ActionRequest
from app.shared.schemas.pagination import ListResponse, listed
from app.shared.services.query import ListQuery, ListQueryDependency, Page

router = APIRouter(prefix="/announcements", tags=TAGS)
read_query = ListQueryDependency(READ_SPEC)
managed_query = ListQueryDependency(MANAGED_SPEC)
ITEM = "/{announcement_id}"


def _reading(
    session: DbSession, access: CanView, now: Now, request: Request
) -> AnnouncementService:
    return AnnouncementService(session, get_registry(request.app), access, now)


def _writing(
    session: DbSession, access: CanPublish, now: Now, request: Request
) -> AnnouncementService:
    return AnnouncementService(session, get_registry(request.app), access, now)


Reading = Annotated[AnnouncementService, Depends(_reading)]
Writing = Annotated[AnnouncementService, Depends(_writing)]


async def _listed(
    service: AnnouncementService, page: Page[Announcement]
) -> ListResponse[AnnouncementListItem]:
    items = await views.list_items(service.session, service.organization_id, page.items)
    return listed(page, items)


async def _read(service: AnnouncementService, announcement: Announcement) -> AnnouncementRead:
    return await views.read(service.session, service.access, announcement)


@router.get("", name="communication_list_announcements", openapi_extra=read_query.openapi_extra)
async def list_announcements(
    service: Reading, query: Annotated[ListQuery, Depends(read_query)]
) -> ListResponse[AnnouncementListItem]:
    """What the caller is told now: published for them, and still shown."""
    return await _listed(service, await service.page(query))


@router.get(
    "/managed",
    name="communication_list_managed_announcements",
    openapi_extra=managed_query.openapi_extra,
)
async def list_managed(
    service: Writing, query: Annotated[ListQuery, Depends(managed_query)]
) -> ListResponse[AnnouncementListItem]:
    """What the caller may write, whatever its status."""
    return await _listed(service, await service.managed_page(query))


@router.post(
    "",
    name="communication_create_announcement",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_announcement(
    payload: AnnouncementCreate, service: Writing, request: Request, response: Response
) -> AnnouncementRead:
    """A draft. `403` for an audience beyond the scope of the caller's permission."""
    announcement = await service.create(payload)
    set_location(
        request, response, "communication_get_announcement", announcement_id=announcement.id
    )
    return await _read(service, announcement)


@router.get(ITEM, name="communication_get_announcement")
async def get_announcement(announcement_id: uuid.UUID, service: Reading) -> AnnouncementRead:
    return await _read(service, await service.get(announcement_id))


@router.patch(ITEM, name="communication_update_announcement", responses=CONFLICT_RESPONSES)
async def update_announcement(
    announcement_id: uuid.UUID, payload: AnnouncementUpdate, service: Writing
) -> AnnouncementRead:
    """Nobody is told of a correction. Whom it is for can only change in a draft."""
    return await _read(service, await service.update(announcement_id, payload))


@router.post(
    f"{ITEM}/actions/publish",
    name="communication_publish_announcement",
    responses=CONFLICT_RESPONSES,
)
async def publish_announcement(
    announcement_id: uuid.UUID, payload: ActionRequest, service: Writing
) -> AnnouncementRead:
    """Shows it to everyone it is for, and tells them."""
    return await _read(service, await service.publish(announcement_id, payload.version))


@router.post(
    f"{ITEM}/actions/withdraw",
    name="communication_withdraw_announcement",
    responses=CONFLICT_RESPONSES,
)
async def withdraw_announcement(
    announcement_id: uuid.UUID, payload: ActionRequest, service: Writing
) -> AnnouncementRead:
    """For good: only those who may write it still see it."""
    return await _read(service, await service.withdraw(announcement_id, payload.version))


@router.delete(
    ITEM,
    name="communication_delete_announcement",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=CONFLICT_RESPONSES,
)
async def delete_announcement(announcement_id: uuid.UUID, service: Writing) -> None:
    """Only a draft."""
    await service.delete(announcement_id)
