"""Rules that every business record shares: scope, lookups, names, references, status changes.

They were first written for the organization structure (P1-08). Every module reuses them instead
of keeping its own copy (Rule §12).
"""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any, Final, Protocol

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.core.permissions import AccessContext
from app.shared.services.scope import OrgScope
from app.shared.services.versioning import ensure_version

# The status value that every record type uses for "in use and selectable", and its opposite.
ACTIVE: Final = "active"
INACTIVE: Final = "inactive"


class StatusRecord(Protocol):
    status: str
    version: int


def organization_wide_scope(access: AccessContext) -> OrgScope:
    """The caller's scope, which must cover the whole active organization.

    A narrower grant (branch, department, team, project, own) is refused rather than widened.
    """
    scope = access.scope
    if not scope.is_organization_wide:
        raise AppError(ErrorCode.PERMISSION_DENIED)
    return scope


def record_scope(access: AccessContext) -> OrgScope:
    """The scope a service works in for the route's permission (D-072).

    Reading (`*.view`) accepts any grant; repositories filter a narrow one by its reach. Any other
    action changes records of the whole organization, so it needs an organization-wide grant.
    """
    if access.grant.permission.endswith(".view"):
        return access.scope
    return organization_wide_scope(access)


def group_wide_scope(access: AccessContext) -> OrgScope:
    """The caller's scope, which must span every organization (`all`).

    For records that belong to no single organization, such as user accounts, or that change the
    group's shape, such as a new company (D-052, D-064).
    """
    scope = access.scope
    if not scope.spans_all_organizations:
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
        elif record.status != ACTIVE:
            self.details.append(field_detail(field, FieldErrorCode.INACTIVE_REFERENCE))
        return record

    def raise_if_any(self) -> None:
        if self.details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=self.details)


@contextmanager
def errors_under(prefix: str) -> Iterator[None]:
    """Names the fields of a part of the request as the client sent them: a service's `ends_on`
    becomes `contract.ends_on`."""
    try:
        yield
    except AppError as error:
        error.details = [
            detail.model_copy(update={"field": f"{prefix}.{detail.field}"})
            for detail in error.details
        ]
        raise


def change_status(
    record: StatusRecord, target: str, version: int, blocker: AppError | None = None
) -> None:
    """Moves a record to `target` (API_CONVENTIONS §2: status changes are actions).

    `blocker` is the error to raise when a business rule forbids the change.
    """
    ensure_version(record.version, version)
    if record.status == target:
        raise AppError(ErrorCode.INVALID_STATE_TRANSITION)
    if blocker is not None:
        raise blocker
    record.status = target
