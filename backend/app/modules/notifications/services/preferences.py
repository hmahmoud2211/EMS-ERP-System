"""A user's email and push choices, per notification type (D-091).

The choices are the account's own, the same in every organization. The list shows every installed
type, whether the active organization sends it on each channel, and what the user chose. A choice
about a type that isn't installed is refused; a mandatory type's email can't be turned off.
"""

from dataclasses import dataclass

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.permissions import Member
from app.core.request_context import locale_var
from app.modules.notifications.enums import Channel
from app.modules.notifications.models import NotificationPreference
from app.modules.notifications.repositories.notifications import NotificationRepository
from app.modules.notifications.schemas.preferences import (
    ChannelPreference,
    PreferencesUpdate,
    TypePreferences,
)
from app.modules.notifications.services import rendering
from app.modules.notifications.services.policy import TypeSettings, open_channels
from app.shared.services.configuration import Configuration
from app.shared.services.notification_types import NotificationRegistry


@dataclass(frozen=True)
class PreferenceService:
    session: AsyncSession
    member: Member
    types: NotificationRegistry
    configuration: Configuration

    async def overview(self) -> list[TypePreferences]:
        repository = NotificationRepository(self.session)
        user_id = self.member.principal.user_id
        settings = await repository.type_settings(self.member.organization_id)
        chosen = await repository.choices([user_id])
        result = []
        for code in sorted(self.types.types):
            kind = self.types.types[code]
            available = open_channels(TypeSettings.of(kind, settings.get(code)), self.configuration)
            channels = [
                ChannelPreference(
                    channel=channel,
                    enabled=kind.mandatory or chosen.get((user_id, code, channel), True),
                    available=channel in available,
                    locked=kind.mandatory,
                )
                for channel in Channel
            ]
            title = rendering.preview(self.types, code, locale_var.get())
            result.append(TypePreferences(type_code=code, title=title, channels=channels))
        return result

    async def update(self, payload: PreferencesUpdate) -> list[TypePreferences]:
        details = []
        for index, change in enumerate(payload.changes):
            kind = self.types.types.get(change.type_code)
            if kind is None:
                details.append(
                    field_detail(f"changes.{index}.type_code", FieldErrorCode.INVALID_CHOICE)
                )
            elif kind.mandatory and not change.enabled:
                details.append(
                    field_detail(f"changes.{index}.enabled", FieldErrorCode.INVALID_CHOICE)
                )
        if details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
        rows = {
            (change.type_code, change.channel): {
                "user_id": self.member.principal.user_id,
                "type_code": change.type_code,
                "channel": change.channel.value,
                "enabled": change.enabled,
            }
            for change in payload.changes
        }
        statement = insert(NotificationPreference).values(list(rows.values()))
        await self.session.execute(
            statement.on_conflict_do_update(
                index_elements=["user_id", "type_code", "channel"],
                set_={
                    "enabled": statement.excluded.enabled,
                    "updated_at": statement.excluded.updated_at,
                },
            )
        )
        await self.session.commit()
        return await self.overview()
