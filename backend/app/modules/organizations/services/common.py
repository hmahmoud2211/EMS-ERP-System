"""Rules shared by every structure record: scope, names, references, and status changes."""

from collections.abc import Mapping
from typing import Any, Protocol

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.core.permissions import AccessContext
from app.modules.organizations.enums import RecordStatus
from app.shared.services.scope import OrgScope
from app.shared.services.versioning import ensure_version


class StatusRecord(Protocol):
    status: str
    version: int


def structure_scope(access: AccessContext) -> OrgScope:
    """The scope for structure records, which are visible organization-wide.

    A grant narrower than the organization (branch, department, team, own) needs the caller's
    placement, which the data-scope resolver provides from P1-12. Until then such grants are
    refused rather than widened.
    """
    scope = access.scope
    if not scope.is_organization_wide:
        raise AppError(ErrorCode.PERMISSION_DENIED)
    return scope


def found[RecordT](record: RecordT | None) -> RecordT:
    """The record, or `404 not_found` when it does not exist or is outside the caller's scope."""
    if record is None:
        raise AppError(ErrorCode.NOT_FOUND)
    return record


def ensure_named(values: Mapping[str, Any], *fields: str) -> None:
    """At least one of a bilingual pair (`name_en`/`name_ar`) must be present (D-018)."""
    if all(values.get(name) is None for name in fields):
        params = {"any_of": list(fields)}
        details = [field_detail(name, FieldErrorCode.REQUIRED, params) for name in fields]
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)


def merged(record: object, changes: Mapping[str, Any], *fields: str) -> dict[str, Any]:
    """The values `fields` will have once `changes` are applied to `record`."""
    return {name: changes.get(name, getattr(record, name)) for name in fields}


def apply(record: object, changes: Mapping[str, Any]) -> None:
    for name, value in changes.items():
        setattr(record, name, value)


class ReferenceCheck:
    """Collects reference problems, so one response lists all of them."""

    def __init__(self) -> None:
        self.details: list[ErrorDetail] = []

    def check[RecordT: StatusRecord](self, field: str, record: RecordT | None) -> RecordT | None:
        if record is None:
            self.details.append(field_detail(field, FieldErrorCode.INVALID_REFERENCE))
        elif record.status != RecordStatus.ACTIVE:
            self.details.append(field_detail(field, FieldErrorCode.INACTIVE_REFERENCE))
        return record

    def raise_if_any(self) -> None:
        if self.details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=self.details)


def change_status(
    record: StatusRecord, target: RecordStatus, version: int, blocker: AppError | None = None
) -> None:
    """Activates or deactivates a record (API_CONVENTIONS §2: status changes are actions).

    `blocker` is the error to raise when a business rule forbids the change.
    """
    ensure_version(record.version, version)
    if record.status == target:
        raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
    if blocker is not None:
        raise blocker
    record.status = target
