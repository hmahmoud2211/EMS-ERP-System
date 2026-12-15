"""A user's choices of email and push, per notification type (D-091)."""

from typing import Annotated

from pydantic import Field

from app.modules.notifications.enums import Channel
from app.modules.notifications.models import TYPE_CODE_MAX_LENGTH
from app.shared.schemas.base import RequestSchema, ResponseSchema

TypeCode = Annotated[str, Field(min_length=3, max_length=TYPE_CODE_MAX_LENGTH)]


class ChannelPreference(ResponseSchema):
    channel: Channel
    # The user's choice; on unless they turned it off.
    enabled: bool
    # Whether the organization sends the type on the channel at all.
    available: bool
    # A mandatory type's email can't be turned off.
    locked: bool


class TypePreferences(ResponseSchema):
    type_code: str
    title: str
    channels: list[ChannelPreference]


class PreferenceChange(RequestSchema):
    type_code: TypeCode
    channel: Channel
    enabled: bool


class PreferencesUpdate(RequestSchema):
    changes: Annotated[list[PreferenceChange], Field(min_length=1, max_length=100)]
