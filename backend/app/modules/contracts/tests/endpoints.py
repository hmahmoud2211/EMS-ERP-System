"""Every endpoint of the module, with its access rule and a valid request for it (D-057).

The records are a colleague's, so a scope decides whether the caller reaches them.
"""

import uuid
from dataclasses import dataclass, fields
from typing import Any, Final

from app.modules.approvals.tests.support import Person
from app.modules.contracts import permissions
from app.modules.contracts.enums import ContractStatus, VariationStatus
from app.modules.contracts.models import ContractMilestone
from app.modules.contracts.tests.support import CONTRACTS, VARIATIONS, Contracting
from tests.support.api import MEMBER, Endpoint

ITEM: Final = f"{CONTRACTS}/{{id}}"
ACTIONS: Final = f"{ITEM}/actions"
OF_CONTRACT: Final = f"{CONTRACTS}/{{parent}}"
MILESTONE: Final = f"{OF_CONTRACT}/milestones/{{id}}"
GUARANTEE: Final = f"{OF_CONTRACT}/guarantees/{{id}}"
VARIATION: Final = f"{OF_CONTRACT}/variations/{{id}}"
# Withdrawn only from an approval in progress, which a record made directly doesn't have.
NEEDS_AN_APPROVAL: Final = frozenset({f"{ACTIONS}/withdraw", f"{VARIATION}/actions/withdraw"})


@dataclass(frozen=True)
class ContractRecords:
    quotation_id: uuid.UUID
    contract_id: uuid.UUID
    milestone_id: uuid.UUID
    guarantee_id: uuid.UUID
    returned_id: uuid.UUID
    approved_id: uuid.UUID
    active_id: uuid.UUID
    variation_id: uuid.UUID
    agreed_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> ContractRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return ContractRecords(*[uuid.uuid7() for _ in fields(ContractRecords)])


async def contract_records(contracting: Contracting, owner: Person) -> ContractRecords:
    """An accepted quotation, a draft contract with its milestones and a guarantee, others as far
    as each action needs, and variations of the active one, all the owner's. Their organization
    approves contracts and variations."""
    approver = await contracting.person()
    await contracting.approved_by(approver)
    await contracting.approved_by(approver, variations=True)
    contract_id = await contracting.contract(owner)
    [milestone, *_] = await contracting.office.all(
        ContractMilestone, ContractMilestone.contract_id == contract_id
    )
    active_id = await contracting.contract(owner, ContractStatus.ACTIVE)
    return ContractRecords(
        quotation_id=await contracting.quoting.quotation(owner, "accepted"),
        contract_id=contract_id,
        milestone_id=milestone.id,
        guarantee_id=await contracting.guarantee(contract_id),
        returned_id=await contracting.contract(owner, ContractStatus.RETURNED),
        approved_id=await contracting.contract(owner, ContractStatus.APPROVED),
        active_id=active_id,
        variation_id=await contracting.variation(active_id),
        agreed_id=await contracting.variation(active_id, VariationStatus.APPROVED),
    )


type ContractEndpoint = Endpoint[ContractRecords]


def _version(_: ContractRecords) -> dict[str, Any]:
    return {"version": 1}


def _converted(records: ContractRecords) -> dict[str, Any]:
    return {"quotation_id": str(records.quotation_id)}


def _guarantee(_: ContractRecords) -> dict[str, Any]:
    return {"kind": "advance_payment", "issuer": "Synthetic Bank", "amount": "100"}


def _variation(_: ContractRecords) -> dict[str, Any]:
    return {"title": "Synthetic extra panel", "amount": "50"}


_UPDATE, _VARIATIONS = permissions.UPDATE, permissions.VARIATIONS_MANAGE
ENDPOINTS: Final[tuple[ContractEndpoint, ...]] = (
    Endpoint("GET", CONTRACTS, permissions.VIEW, "contract"),
    Endpoint("POST", CONTRACTS, permissions.CREATE, "contract", _converted),
    Endpoint("GET", ITEM, MEMBER, "contract"),
    Endpoint("PATCH", ITEM, _UPDATE, "contract", lambda _: {"version": 1, "title": "Renamed"}),
    Endpoint("DELETE", ITEM, permissions.DELETE, "contract"),
    Endpoint("POST", f"{ACTIONS}/submit", _UPDATE, "contract", _version),
    Endpoint("POST", f"{ACTIONS}/withdraw", _UPDATE, "returned", _version),
    Endpoint("POST", f"{ACTIONS}/sign", _UPDATE, "approved", _version),
    Endpoint("POST", f"{ACTIONS}/complete", _UPDATE, "active", _version),
    Endpoint(
        "POST",
        f"{ACTIONS}/terminate",
        _UPDATE,
        "approved",
        lambda _: {"version": 1, "reason": "Synthetic reason"},
    ),
    Endpoint(
        "POST",
        f"{ITEM}/milestones",
        _UPDATE,
        "contract",
        lambda _: {"title": "Synthetic handover", "amount": "10"},
    ),
    Endpoint(
        "PATCH",
        MILESTONE,
        _UPDATE,
        "milestone",
        lambda _: {"version": 1, "title": "Synthetic delivery"},
        parent="contract",
    ),
    Endpoint("DELETE", MILESTONE, _UPDATE, "milestone", parent="contract"),
    Endpoint("POST", f"{ITEM}/guarantees", _UPDATE, "contract", _guarantee),
    Endpoint(
        "PATCH",
        GUARANTEE,
        _UPDATE,
        "guarantee",
        lambda _: {"version": 1, "reference": "SYN-LG-1"},
        parent="contract",
    ),
    Endpoint(
        "POST", f"{GUARANTEE}/actions/release", _UPDATE, "guarantee", _version, parent="contract"
    ),
    Endpoint("DELETE", GUARANTEE, _UPDATE, "guarantee", parent="contract"),
    Endpoint("GET", f"{ITEM}/variations", MEMBER, "active"),
    Endpoint("POST", f"{ITEM}/variations", _VARIATIONS, "active", _variation),
    Endpoint("GET", f"{VARIATIONS}/{{id}}", MEMBER, "variation"),
    Endpoint(
        "PATCH",
        VARIATION,
        _VARIATIONS,
        "variation",
        lambda _: {"version": 1, "extension_days": 10},
        parent="active",
    ),
    Endpoint("DELETE", VARIATION, _VARIATIONS, "variation", parent="active"),
    Endpoint(
        "POST", f"{VARIATION}/actions/submit", _VARIATIONS, "variation", _version, parent="active"
    ),
    Endpoint(
        "POST", f"{VARIATION}/actions/withdraw", _VARIATIONS, "variation", _version, parent="active"
    ),
    Endpoint(
        "POST",
        f"{VARIATION}/actions/accept",
        permissions.AMENDMENTS_MANAGE,
        "agreed",
        _version,
        parent="active",
        keyed=True,
    ),
    Endpoint(
        "POST",
        f"{VARIATION}/actions/decline",
        permissions.AMENDMENTS_MANAGE,
        "agreed",
        _version,
        parent="active",
    ),
)
