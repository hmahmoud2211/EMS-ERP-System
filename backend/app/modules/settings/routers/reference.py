"""Reference lists for the app's choices: `/time-zones` (D-083)."""

from fastapi import APIRouter, Depends

from app.core.permissions import require_authenticated
from app.modules.settings.routers.common import TAGS
from app.modules.settings.schemas.reference import TimeZoneList
from app.modules.settings.services.reference import selectable_time_zones

router = APIRouter(tags=TAGS, dependencies=[Depends(require_authenticated)])


@router.get("/time-zones", name="settings_list_time_zones")
async def list_time_zones() -> TimeZoneList:
    """The time zones to choose from, for anyone signed in. Each is accepted by `PATCH /me`."""
    return TimeZoneList(items=list(selectable_time_zones()))
