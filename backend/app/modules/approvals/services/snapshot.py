"""What an instance keeps of its record at submission, for the conditions (D-089).

The owning module's facts are checked against the ones it declared: a mismatch is a programming
error, not a client one. Values are stored as JSON: decimals and ids as strings.
"""

import uuid
from decimal import Decimal
from typing import Any

from app.shared.services.approvables import (
    ApprovableType,
    ApprovalSubject,
    Fact,
    FactKind,
    FactValue,
)
from app.shared.services.placement import Placement

_TYPES: dict[FactKind, type | tuple[type, ...]] = {
    FactKind.DECIMAL: Decimal,
    FactKind.STRING: str,
    FactKind.CHOICE: str,
    FactKind.UUID: uuid.UUID,
    FactKind.BOOLEAN: bool,
}


def _fits(value: FactValue, fact: Fact) -> bool:
    if value is None:
        return True
    if isinstance(value, bool) and fact.kind is not FactKind.BOOLEAN:
        return False
    if not isinstance(value, _TYPES[fact.kind]):
        return False
    return fact.kind is not FactKind.CHOICE or value in fact.choices


def facts_of(
    subject: ApprovalSubject, approvable: ApprovableType, placement: Placement | None
) -> dict[str, Any]:
    """The JSON snapshot of the subject's facts and the requester's branch and department."""
    if (subject.amount is None) != (subject.currency_code is None):
        msg = f"{subject.entity_type}: an amount needs a currency, and only an amount has one"
        raise ValueError(msg)
    declared = {fact.name: fact for fact in approvable.facts}
    snapshot: dict[str, Any] = {}
    for name, value in subject.facts.items():
        fact = declared.get(name)
        if fact is None or not _fits(value, fact):
            msg = f"{subject.entity_type}: fact {name!r} is undeclared or of the wrong kind"
            raise ValueError(msg)
        snapshot[name] = value if value is None or isinstance(value, bool) else str(value)
    if placement is not None:
        snapshot["requester_branch_id"] = str(placement.branch_id)
        snapshot["requester_department_id"] = str(placement.department_id)
    return snapshot
