"""Every endpoint of the module, with its access rule and a valid request for it (D-057)."""

import uuid
from dataclasses import dataclass, fields
from typing import Any, Final

from app.modules.employees.tests.profiles import IBAN
from app.modules.procurement.permissions import (
    BANK_DETAILS_MANAGE,
    PRICES_VIEW,
    REQUESTS_CREATE,
    SUPPLIERS_APPROVE,
    SUPPLIERS_MANAGE,
    VIEW,
)
from app.modules.procurement.tests.support import (
    ACCOUNTS,
    CATEGORIES,
    DETAILS,
    PRICES,
    REQUESTS,
    SUPPLIERS,
    PurchasingOffice,
)
from tests.support.api import MEMBER, Endpoint


@dataclass(frozen=True)
class ProcurementRecords:
    supplier_id: uuid.UUID
    idle_supplier_id: uuid.UUID
    category_id: uuid.UUID
    idle_category_id: uuid.UUID
    contact_id: uuid.UUID
    evaluation_id: uuid.UUID
    price_id: uuid.UUID
    product_id: uuid.UUID
    account_id: uuid.UUID
    approved_account_id: uuid.UUID
    request_id: uuid.UUID
    approved_request_id: uuid.UUID
    warehouse_id: uuid.UUID
    unit_id: uuid.UUID

    def id_of(self, resource: str) -> uuid.UUID:
        value: uuid.UUID = getattr(self, f"{resource}_id")
        return value


def placeholder_records() -> ProcurementRecords:
    """Random ids, for requests that are refused before any record is looked up."""
    return ProcurementRecords(*[uuid.uuid7() for _ in fields(ProcurementRecords)])


async def procurement_records(office: PurchasingOffice) -> ProcurementRecords:
    """The accounts are another supplier's, so that the first one can be deleted."""
    supplier_id, paid_id = await office.supplier(), await office.supplier()
    asker, approver = await office.person(), await office.person()
    await office.approved_by(approver)
    return ProcurementRecords(
        supplier_id=supplier_id,
        idle_supplier_id=await office.supplier(status="inactive"),
        category_id=await office.supplier_category(),
        idle_category_id=await office.supplier_category(status="inactive"),
        contact_id=await office.contact(supplier_id),
        evaluation_id=await office.evaluation(supplier_id),
        price_id=await office.price(supplier_id),
        product_id=await office.product(),
        account_id=await office.account(paid_id, asker.user_id),
        approved_account_id=await office.account(
            paid_id, asker.user_id, approved_by=approver.user_id
        ),
        request_id=await office.request(asker.user_id),
        approved_request_id=await office.request(asker.user_id, status="approved"),
        warehouse_id=await office.warehouse(),
        unit_id=await office.unit(),
    )


type ProcurementEndpoint = Endpoint[ProcurementRecords]


def _version(_: ProcurementRecords) -> dict[str, Any]:
    return {"version": 1}


def _noted(_: ProcurementRecords) -> dict[str, Any]:
    return {"version": 1, "note": "Synthetic"}


def _named(_: ProcurementRecords) -> dict[str, Any]:
    return {"name_en": "Synthetic newcomer"}


def _renamed(_: ProcurementRecords) -> dict[str, Any]:
    return {"version": 1, "name_en": "Synthetic, renamed"}


def _entry(_: ProcurementRecords) -> dict[str, Any]:
    return {"code": f"SYN-{uuid.uuid7().hex[-10:]}", "name_en": "Synthetic"}


def _contact(_: ProcurementRecords) -> dict[str, Any]:
    return {"name": "Synthetic contact"}


def _evaluation(_: ProcurementRecords) -> dict[str, Any]:
    scores = {"quality": 5, "delivery": 4, "price": 3, "service": 5}
    return {"evaluated_on": "2026-01-01"} | scores


def _price(records: ProcurementRecords) -> dict[str, Any]:
    return {
        "supplier_id": str(records.supplier_id),
        "product_id": str(records.product_id),
        "unit_price": "12.50",
        "currency_code": "EGP",
        "valid_from": "2026-01-01",
    }


def _account(records: ProcurementRecords) -> dict[str, Any]:
    return DETAILS | {"supplier_id": str(records.supplier_id), "number": IBAN}


def _request(records: ProcurementRecords) -> dict[str, Any]:
    line = {"description": "Synthetic", "unit_id": str(records.unit_id), "quantity": "2"}
    return {
        "title": "Synthetic request",
        "warehouse_id": str(records.warehouse_id),
        "currency_code": "EGP",
        "lines": [line],
    }


def _reasoned(_: ProcurementRecords) -> dict[str, Any]:
    return {"version": 1, "reason": "Synthetic"}


def _actions(
    path: str, permission: str, *actions: tuple[str, str, Any]
) -> tuple[ProcurementEndpoint, ...]:
    return tuple(
        Endpoint("POST", f"{path}/{{id}}/actions/{action}", permission, resource, body)
        for action, resource, body in actions
    )


_SUPPLIER: Final = f"{SUPPLIERS}/{{id}}"
_CONTACTS: Final = f"{SUPPLIERS}/{{parent}}/contacts"
_EVALUATIONS: Final = f"{SUPPLIERS}/{{parent}}/evaluations"

SUPPLIER_ENDPOINTS: Final[tuple[ProcurementEndpoint, ...]] = (
    Endpoint("GET", SUPPLIERS, VIEW, "supplier"),
    Endpoint("POST", SUPPLIERS, SUPPLIERS_MANAGE, "supplier", _named),
    Endpoint("GET", _SUPPLIER, VIEW, "supplier"),
    Endpoint("PATCH", _SUPPLIER, SUPPLIERS_MANAGE, "supplier", _renamed),
    Endpoint("DELETE", _SUPPLIER, SUPPLIERS_MANAGE, "supplier"),
    *_actions(
        *(SUPPLIERS, SUPPLIERS_MANAGE),
        *(("activate", "idle_supplier", _version), ("deactivate", "supplier", _version)),
    ),
    *_actions(
        *(SUPPLIERS, SUPPLIERS_APPROVE),
        *(("approve", "supplier", _version), ("refuse", "supplier", _noted)),
    ),
    Endpoint("GET", f"{_SUPPLIER}/contacts", VIEW, "supplier"),
    Endpoint("POST", f"{_SUPPLIER}/contacts", SUPPLIERS_MANAGE, "supplier", _contact),
    Endpoint(
        *("PATCH", f"{_CONTACTS}/{{id}}", SUPPLIERS_MANAGE, "contact"),
        body=lambda _: {"version": 1, "job_title": "Synthetic"},
        parent="supplier",
    ),
    Endpoint(*("DELETE", f"{_CONTACTS}/{{id}}", SUPPLIERS_MANAGE, "contact"), parent="supplier"),
    Endpoint("GET", f"{_SUPPLIER}/evaluations", VIEW, "supplier"),
    Endpoint("POST", f"{_SUPPLIER}/evaluations", SUPPLIERS_MANAGE, "supplier", _evaluation),
    Endpoint(
        *("DELETE", f"{_EVALUATIONS}/{{id}}", SUPPLIERS_MANAGE, "evaluation"), parent="supplier"
    ),
    Endpoint("GET", CATEGORIES, VIEW, "category"),
    Endpoint("POST", CATEGORIES, SUPPLIERS_MANAGE, "category", _entry),
    Endpoint("GET", f"{CATEGORIES}/{{id}}", VIEW, "category"),
    Endpoint("PATCH", f"{CATEGORIES}/{{id}}", SUPPLIERS_MANAGE, "category", _renamed),
    Endpoint("DELETE", f"{CATEGORIES}/{{id}}", SUPPLIERS_MANAGE, "category"),
    *_actions(
        *(CATEGORIES, SUPPLIERS_MANAGE),
        *(("activate", "idle_category", _version), ("deactivate", "category", _version)),
    ),
    Endpoint("GET", PRICES, PRICES_VIEW, "price"),
    Endpoint("POST", PRICES, SUPPLIERS_MANAGE, "price", _price),
    Endpoint("GET", f"{PRICES}/{{id}}", PRICES_VIEW, "price"),
    Endpoint(
        *("PATCH", f"{PRICES}/{{id}}", SUPPLIERS_MANAGE, "price"),
        body=lambda _: {"version": 1, "unit_price": "11"},
    ),
    Endpoint("DELETE", f"{PRICES}/{{id}}", SUPPLIERS_MANAGE, "price"),
    Endpoint("GET", ACCOUNTS, BANK_DETAILS_MANAGE, "account"),
    Endpoint("POST", ACCOUNTS, BANK_DETAILS_MANAGE, "account", _account),
    Endpoint("GET", f"{ACCOUNTS}/{{id}}", BANK_DETAILS_MANAGE, "account"),
    Endpoint("GET", f"{ACCOUNTS}/{{id}}/number", BANK_DETAILS_MANAGE, "account"),
    *_actions(
        *(ACCOUNTS, BANK_DETAILS_MANAGE),
        *(("approve", "account", _version), ("reject", "account", _noted)),
        *(("cancel", "account", _version), ("close", "approved_account", _version)),
    ),
)
# Within the reach of a grant (`test_request_scopes`), and read by approvers without one.
REQUEST_ENDPOINTS: Final[tuple[ProcurementEndpoint, ...]] = (
    Endpoint("GET", REQUESTS, VIEW, "request"),
    Endpoint("POST", REQUESTS, REQUESTS_CREATE, "request", _request),
    Endpoint("GET", f"{REQUESTS}/{{id}}", MEMBER, "request"),
    Endpoint(
        *("PATCH", f"{REQUESTS}/{{id}}", REQUESTS_CREATE, "request"),
        body=lambda _: {"version": 1, "title": "Synthetic, renamed"},
    ),
    Endpoint("DELETE", f"{REQUESTS}/{{id}}", REQUESTS_CREATE, "request"),
    *_actions(
        *(REQUESTS, REQUESTS_CREATE),
        *(("submit", "request", _version), ("withdraw", "request", _version)),
        ("cancel", "approved_request", _reasoned),
    ),
)
ENDPOINTS: Final = (*SUPPLIER_ENDPOINTS, *REQUEST_ENDPOINTS)
# A draft has no approval to withdraw.
NEEDS_AN_APPROVAL: Final = frozenset({f"{REQUESTS}/{{id}}/actions/withdraw"})
# What only whoever asked for it may do.
OWN_ONLY: Final = frozenset({f"{ACCOUNTS}/{{id}}/actions/cancel"})
