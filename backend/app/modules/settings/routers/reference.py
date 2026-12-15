"""Reference lists for the app's choices: `/time-zones` (D-083) and `/currencies` (D-095)."""

from fastapi import APIRouter, Depends

from app.core.database import DbSession
from app.core.permissions import require_authenticated
from app.modules.settings.routers.common import TAGS
from app.modules.settings.schemas.reference import CurrencyList, CurrencyRead, TimeZoneList
from app.modules.settings.services.currencies import currencies
from app.modules.settings.services.reference import selectable_time_zones

router = APIRouter(tags=TAGS, dependencies=[Depends(require_authenticated)])


@router.get("/time-zones", name="settings_list_time_zones")
async def list_time_zones() -> TimeZoneList:
    """The time zones to choose from, for anyone signed in. Each is accepted by `PATCH /me`."""
    return TimeZoneList(items=list(selectable_time_zones()))


@router.get("/currencies", name="settings_list_currencies")
async def list_currencies(session: DbSession, is_active: bool | None = None) -> CurrencyList:
    """Every currency, by code, for anyone signed in. A choice for something new offers the active
    ones (`is_active=true`)."""
    records = await currencies(session, is_active=is_active)
    return CurrencyList(items=[CurrencyRead.model_validate(each) for each in records])
