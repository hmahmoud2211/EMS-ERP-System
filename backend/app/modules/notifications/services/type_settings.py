"""An organization's settings of each notification type (D-091): whether it sends the type at all,
and on email and push. Changing them needs `notifications.types.manage` for the whole organization.
A mandatory type can't be turned off, nor its email.
"""

from dataclasses import dataclass
from typing import Any, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import AccessContext
from app.core.request_context import locale_var
from app.modules.notifications.models import NotificationTypeSetting
from app.modules.notifications.repositories.notifications import NotificationRepository
from app.modules.notifications.schemas.type_settings import TypeSettingRead, TypeSettingWrite
from app.modules.notifications.services import rendering
from app.modules.notifications.services.policy import TypeSettings
from app.shared.services.locks import lock_for_transaction
from app.shared.services.notification_types import NotificationRegistry, NotificationType
from app.shared.services.records import organization_wide_scope

SETTINGS_LOCK: Final = "notifications.type_settings"


@dataclass(frozen=True)
class TypeSettingService:
    session: AsyncSession
    access: AccessContext
    types: NotificationRegistry

    async def overview(self) -> list[TypeSettingRead]:
        organization_wide_scope(self.access)
        saved = await NotificationRepository(self.session).type_settings(
            self.access.organization_id
        )
        return [
            self._read(self.types.types[code], saved.get(code)) for code in sorted(self.types.types)
        ]

    async def save(self, type_code: str, payload: TypeSettingWrite) -> TypeSettingRead:
        organization_wide_scope(self.access)
        kind = self.types.types.get(type_code)
        if kind is None:
            raise AppError(ErrorCode.NOT_FOUND)
        if kind.mandatory and not (payload.enabled and payload.email_enabled):
            field = "enabled" if not payload.enabled else "email_enabled"
            raise AppError(
                ErrorCode.VALIDATION_ERROR,
                details=[field_detail(field, FieldErrorCode.INVALID_CHOICE)],
            )
        # One administrator at a time, so two first saves don't both insert.
        await lock_for_transaction(self.session, SETTINGS_LOCK, self.access.organization_id)
        repository = NotificationRepository(self.session)
        row = await repository.type_setting(self.access.organization_id, type_code)
        if row is None:
            row = NotificationTypeSetting(
                organization_id=self.access.organization_id, type_code=type_code
            )
            self.session.add(row)
        row.enabled = payload.enabled
        row.email_enabled = payload.email_enabled
        row.push_enabled = payload.push_enabled
        await self.session.commit()
        return self._read(kind, row)

    @staticmethod
    def _read(kind: NotificationType[Any], row: NotificationTypeSetting | None) -> TypeSettingRead:
        settings = TypeSettings.of(kind, row)
        return TypeSettingRead(
            type_code=kind.code,
            title=rendering.preview_of(kind, locale_var.get()),
            priority=kind.priority,
            mandatory=kind.mandatory,
            enabled=settings.enabled,
            email_enabled=settings.email,
            push_enabled=settings.push,
            customized=row is not None,
        )
