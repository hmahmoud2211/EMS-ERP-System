"""Switching a currency on or off for every organization: `/currencies/{code}/actions/…` (D-095).

`GET /currencies` is in `reference.py`: anyone signed in may read the list.
"""

from typing import Annotated

from fastapi import APIRouter, Path

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.modules.settings.routers.common import TAGS, CanManageCurrencies
from app.modules.settings.schemas.reference import CurrencyRead
from app.modules.settings.services.currencies import CurrencyService

router = APIRouter(prefix="/currencies", tags=TAGS, responses=error_responses(409))
CurrencyPath = Annotated[str, Path(pattern="^[A-Z]{3}$", examples=["AED"])]


@router.post("/{code}/actions/activate", name="settings_activate_currency")
async def activate_currency(
    code: CurrencyPath, session: DbSession, access: CanManageCurrencies
) -> CurrencyRead:
    return CurrencyRead.model_validate(await CurrencyService(session, access).activate(code))


@router.post("/{code}/actions/deactivate", name="settings_deactivate_currency")
async def deactivate_currency(
    code: CurrencyPath, session: DbSession, access: CanManageCurrencies
) -> CurrencyRead:
    """It can't be chosen for anything new; records that use it keep it. `409
    settings.base_currency` while an organization keeps its accounts in it."""
    return CurrencyRead.model_validate(await CurrencyService(session, access).deactivate(code))
