"""The caller's email and push choices: `/me/notification-preferences` (D-091)."""

from fastapi import APIRouter, Request

from app.core.database import DbSession
from app.modules.notifications.routers.common import TAGS, Own
from app.modules.notifications.schemas.preferences import PreferencesUpdate, TypePreferences
from app.modules.notifications.services.preferences import PreferenceService
from app.shared.registries import get_registry
from app.shared.services.configuration import get_configuration

router = APIRouter(prefix="/me/notification-preferences", tags=TAGS)


async def _service(session: DbSession, member: Own, request: Request) -> PreferenceService:
    source = get_configuration(request)
    configuration = await source.for_organization(session, member.organization_id)
    types = get_registry(request.app).notifications
    return PreferenceService(session, member, types, configuration)


@router.get("", name="notifications_get_preferences")
async def get_preferences(
    session: DbSession, member: Own, request: Request
) -> list[TypePreferences]:
    """Every type, with whether the active organization sends it by email and push."""
    return await (await _service(session, member, request)).overview()


@router.put("", name="notifications_update_preferences")
async def update_preferences(
    payload: PreferencesUpdate, session: DbSession, member: Own, request: Request
) -> list[TypePreferences]:
    """The account's choices, the same in every organization."""
    return await (await _service(session, member, request)).update(payload)
