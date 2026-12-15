"""An organization's settings of a notification type (D-091)."""

from app.shared.schemas.base import RequestSchema, ResponseSchema
from app.shared.services.notification_types import Priority


class TypeSettingRead(ResponseSchema):
    type_code: str
    title: str
    priority: Priority
    mandatory: bool
    # The organization's choices, else the type's defaults.
    enabled: bool
    email_enabled: bool
    push_enabled: bool
    # Whether the organization saved its own choices.
    customized: bool


class TypeSettingWrite(RequestSchema):
    enabled: bool
    email_enabled: bool
    push_enabled: bool
