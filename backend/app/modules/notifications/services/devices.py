"""Push devices (D-091): the app registers its installation's push token for the current sign-in
session, and removes it when it no longer wants push there. Signing out stops push to the device
without a call, because push goes only to devices of live sessions.

A token is one installation's. Registering a token that another account or session held moves it,
so a handed-over phone never gets the previous user's pushes.
"""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ErrorCode
from app.core.permissions import Member
from app.modules.notifications.models import PushDevice
from app.modules.notifications.schemas.devices import PushDeviceCreate
from app.shared.services.locks import lock_for_transaction

DEVICE_LOCK: Final = "notifications.push_device"


def token_id(token: str) -> uuid.UUID:
    """A stable id of the token, for the lock."""
    return uuid.uuid5(uuid.NAMESPACE_OID, token)


@dataclass(frozen=True)
class DeviceService:
    session: AsyncSession
    member: Member

    async def register(self, payload: PushDeviceCreate) -> PushDevice:
        principal = self.member.principal
        if principal.session_id is None:
            raise AppError(ErrorCode.PERMISSION_DENIED)
        # One registration of a token at a time, so two first ones don't both insert.
        await lock_for_transaction(self.session, DEVICE_LOCK, token_id(payload.token))
        statement = select(PushDevice).where(PushDevice.token == payload.token)
        device = (await self.session.execute(statement)).scalar_one_or_none()
        if device is not None and (device.user_id, device.session_id) != (
            principal.user_id,
            principal.session_id,
        ):
            await self.session.delete(device)
            await self.session.flush()
            device = None
        if device is None:
            device = PushDevice(
                user_id=principal.user_id,
                session_id=principal.session_id,
                platform=payload.platform.value,
                token=payload.token,
            )
            self.session.add(device)
        else:
            device.platform = payload.platform.value
            device.last_seen_at = datetime.now(UTC)
        await self.session.commit()
        await self.session.refresh(device)
        return device

    async def remove(self, device_id: uuid.UUID) -> None:
        """Only the caller's own; anyone else's looks missing."""
        statement = delete(PushDevice).where(
            PushDevice.id == device_id, PushDevice.user_id == self.member.principal.user_id
        )
        if not (await self.session.execute(statement.returning(PushDevice.id))).all():
            raise AppError(ErrorCode.NOT_FOUND)
        await self.session.commit()
