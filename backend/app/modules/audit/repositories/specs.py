"""List-endpoint specifications of the audit viewers (API_CONVENTIONS §6). Newest first."""

from app.modules.auth.interface import LoginEvent, LoginEventType
from app.shared.models.audit import (
    ActorType,
    AuditEvent,
    SecurityEvent,
    SecurityEventType,
    SecuritySeverity,
)
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

AUDIT_EVENT_SPEC = QuerySpec(
    tiebreaker=AuditEvent.id,
    default_sort=("-occurred_at",),
    filters=(
        FilterField("occurred_at", AuditEvent.occurred_at, FieldType.DATETIME),
        FilterField("organization_id", AuditEvent.organization_id, FieldType.UUID, nullable=True),
        FilterField("actor_user_id", AuditEvent.actor_user_id, FieldType.UUID, nullable=True),
        FilterField(
            "actor_type", AuditEvent.actor_type, FieldType.CHOICE, choices=tuple(ActorType)
        ),
        FilterField("action", AuditEvent.action, FieldType.STRING),
        FilterField("entity_type", AuditEvent.entity_type, FieldType.STRING, nullable=True),
        FilterField("entity_id", AuditEvent.entity_id, FieldType.UUID, nullable=True),
        FilterField("request_id", AuditEvent.request_id, FieldType.STRING, nullable=True),
    ),
    sorts=(SortField("occurred_at", AuditEvent.occurred_at, FieldType.DATETIME),),
)

SECURITY_EVENT_SPEC = QuerySpec(
    tiebreaker=SecurityEvent.id,
    default_sort=("-occurred_at",),
    filters=(
        FilterField("occurred_at", SecurityEvent.occurred_at, FieldType.DATETIME),
        FilterField(
            "organization_id", SecurityEvent.organization_id, FieldType.UUID, nullable=True
        ),
        FilterField("user_id", SecurityEvent.user_id, FieldType.UUID, nullable=True),
        FilterField(
            "event_type",
            SecurityEvent.event_type,
            FieldType.CHOICE,
            choices=tuple(SecurityEventType),
        ),
        FilterField(
            "severity", SecurityEvent.severity, FieldType.CHOICE, choices=tuple(SecuritySeverity)
        ),
    ),
    sorts=(SortField("occurred_at", SecurityEvent.occurred_at, FieldType.DATETIME),),
)

LOGIN_EVENT_SPEC = QuerySpec(
    tiebreaker=LoginEvent.id,
    default_sort=("-occurred_at",),
    filters=(
        FilterField("occurred_at", LoginEvent.occurred_at, FieldType.DATETIME),
        FilterField("user_id", LoginEvent.user_id, FieldType.UUID, nullable=True),
        FilterField(
            "event_type", LoginEvent.event_type, FieldType.CHOICE, choices=tuple(LoginEventType)
        ),
    ),
    sorts=(SortField("occurred_at", LoginEvent.occurred_at, FieldType.DATETIME),),
)
