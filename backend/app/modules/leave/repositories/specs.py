"""List-endpoint specifications of the leave module (API_CONVENTIONS §6)."""

from typing import Final

from app.modules.approvals.interface import InstanceStatus
from app.modules.employees.interface import employee_text
from app.modules.leave.enums import LeaveEntryKind, LeaveOrigin
from app.modules.leave.models import LeaveLedgerEntry, LeavePolicy, LeaveRequest, LeaveType
from app.modules.organizations.interface import RecordStatus
from app.shared.services.query import FieldType, FilterField, QuerySpec, SortField

_STRING, _CHOICE, _UUID, _DATE = (
    FieldType.STRING,
    FieldType.CHOICE,
    FieldType.UUID,
    FieldType.DATE,
)

TYPE_SPEC: Final = QuerySpec(
    tiebreaker=LeaveType.id,
    default_sort=("code",),
    filters=(
        FilterField("status", LeaveType.status, _CHOICE, choices=tuple(RecordStatus)),
        FilterField("has_balance", LeaveType.has_balance, FieldType.BOOLEAN),
    ),
    sorts=(
        SortField("code", LeaveType.code, _STRING),
        SortField("name_en", LeaveType.name_en, _STRING, nullable=True),
        SortField("name_ar", LeaveType.name_ar, _STRING, nullable=True),
    ),
    search_columns=(LeaveType.code, LeaveType.name_en, LeaveType.name_ar),
)

POLICY_SPEC: Final = QuerySpec(
    tiebreaker=LeavePolicy.id,
    default_sort=("-starts_on",),
    filters=(
        FilterField("leave_type_id", LeavePolicy.leave_type_id, _UUID),
        FilterField("branch_id", LeavePolicy.branch_id, _UUID, nullable=True),
        FilterField("starts_on", LeavePolicy.starts_on, _DATE),
    ),
    sorts=(SortField("starts_on", LeavePolicy.starts_on, _DATE),),
)

# The reason may be medical, so nobody finds a leave by it.
REQUEST_SPEC: Final = QuerySpec(
    tiebreaker=LeaveRequest.id,
    default_sort=("-starts_on",),
    filters=(
        FilterField("employee_id", LeaveRequest.employee_id, _UUID),
        FilterField("leave_type_id", LeaveRequest.leave_type_id, _UUID),
        FilterField("status", LeaveRequest.status, _CHOICE, choices=tuple(InstanceStatus)),
        FilterField("origin", LeaveRequest.origin, _CHOICE, choices=tuple(LeaveOrigin)),
        FilterField("starts_on", LeaveRequest.starts_on, _DATE),
        FilterField("ends_on", LeaveRequest.ends_on, _DATE),
    ),
    sorts=(
        SortField("starts_on", LeaveRequest.starts_on, _DATE),
        SortField("created_at", LeaveRequest.created_at, FieldType.DATETIME),
    ),
    search_columns=(LeaveRequest.number, employee_text(LeaveRequest.employee_id)),
)

LEDGER_SPEC: Final = QuerySpec(
    tiebreaker=LeaveLedgerEntry.id,
    default_sort=("-effective_on",),
    filters=(
        FilterField("employee_id", LeaveLedgerEntry.employee_id, _UUID),
        FilterField("leave_type_id", LeaveLedgerEntry.leave_type_id, _UUID),
        FilterField("kind", LeaveLedgerEntry.kind, _CHOICE, choices=tuple(LeaveEntryKind)),
        FilterField("effective_on", LeaveLedgerEntry.effective_on, _DATE),
    ),
    sorts=(
        SortField("effective_on", LeaveLedgerEntry.effective_on, _DATE),
        SortField("created_at", LeaveLedgerEntry.created_at, FieldType.DATETIME),
    ),
)

# Of a period, which the route takes.
CALENDAR_SPEC: Final = QuerySpec(
    tiebreaker=LeaveRequest.id,
    default_sort=("starts_on",),
    filters=(FilterField("employee_id", LeaveRequest.employee_id, _UUID),),
    sorts=(SortField("starts_on", LeaveRequest.starts_on, _DATE),),
)
