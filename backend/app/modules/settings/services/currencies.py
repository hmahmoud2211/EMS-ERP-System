"""Currencies: the reference list, and which of them the deployment uses (P2-09, D-095).

Every organization shares the list, so switching one on or off needs a group-wide grant. A currency
that is off can't be chosen for anything new; records that already use it keep it. Currencies have
no version: the action names the state it wants.
"""

from sqlalchemy import exists, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import AccessContext
from app.modules.organizations.interface import Organization
from app.modules.settings.exceptions import SettingsError, settings_error
from app.shared.models.reference import Currency
from app.shared.repositories.reference import get_currency
from app.shared.services.audit.events import record_event
from app.shared.services.records import found, group_wide_scope


async def currencies(session: AsyncSession, *, is_active: bool | None = None) -> list[Currency]:
    """By code; every one of them, or only those that are on, or off."""
    statement = select(Currency).order_by(Currency.code)
    if is_active is not None:
        statement = statement.where(Currency.is_active.is_(is_active))
    return list((await session.execute(statement)).scalars())


class CurrencyService:
    def __init__(self, session: AsyncSession, access: AccessContext) -> None:
        group_wide_scope(access)
        self.session = session

    async def activate(self, code: str) -> Currency:
        return await self._switch(code, active=True)

    async def deactivate(self, code: str) -> Currency:
        """Refused while an organization keeps its accounts in it."""
        return await self._switch(code, active=False)

    async def _switch(self, code: str, *, active: bool) -> Currency:
        currency = found(await get_currency(self.session, code, lock=True))
        if currency.is_active == active:
            raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
        if not active and await self._is_a_base_currency(code):
            raise settings_error(SettingsError.BASE_CURRENCY)
        currency.is_active = active
        action = f"settings.currency.{'activated' if active else 'deactivated'}"
        record_event(self.session, action, organization_id=None, details={"code": code})
        await self.session.commit()
        return currency

    async def _is_a_base_currency(self, code: str) -> bool:
        statement = exists().where(Organization.base_currency_code == code)
        return bool(await self.session.scalar(select(statement)))
