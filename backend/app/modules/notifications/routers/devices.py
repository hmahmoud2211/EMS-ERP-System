"""The caller's push devices: `/push-devices` (D-091)."""

import uuid

from fastapi import APIRouter, Depends, Response, status

from app.core.database import DbSession
from app.core.idempotency import idempotency_unsupported
from app.modules.notifications.routers.common import TAGS, Own
from app.modules.notifications.schemas.devices import PushDeviceCreate, PushDeviceRead
from app.modules.notifications.services.devices import DeviceService

router = APIRouter(prefix="/push-devices", tags=TAGS)


@router.post(
    "",
    name="notifications_register_device",
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(idempotency_unsupported)],
)
async def register_device(
    payload: PushDeviceCreate, session: DbSession, member: Own
) -> PushDeviceRead:
    """Registers this installation's push token for the current sign-in session. Repeating it is
    harmless, so it takes no `Idempotency-Key`: the token would be stored with one."""
    device = await DeviceService(session, member).register(payload)
    return PushDeviceRead.model_validate(device)


@router.delete(
    "/{device_id}", name="notifications_remove_device", status_code=status.HTTP_204_NO_CONTENT
)
async def remove_device(device_id: uuid.UUID, session: DbSession, member: Own) -> Response:
    await DeviceService(session, member).remove(device_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
