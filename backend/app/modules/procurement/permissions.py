"""Permissions of the `procurement` module (PERMISSIONS §4, D-166 to D-171).

Their descriptions are `permissions.procurement.*` in the module's catalogs. Suppliers are the whole
organization's: `procurement.view` at any scope reads them with their contacts and evaluations.
Everything else about them needs an organization-wide grant. Purchase requests are within the reach
of a grant, as `services/request_desk` says, and a request for quotation is seen by whoever sees the
purchase request it is for. The prices in quotations are read with `procurement.prices.view`.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "procurement"

VIEW: Final = "procurement.view"
# Suppliers with their categories, contacts, prices, and evaluations.
SUPPLIERS_MANAGE: Final = "procurement.suppliers.manage"
# Putting a supplier on the approved list, and taking it off.
SUPPLIERS_APPROVE: Final = "procurement.suppliers.approve"
# What suppliers ask for their products: confidential (SECURITY §7).
PRICES_VIEW: Final = "procurement.prices.view"
# Asking for a bank account, and deciding on one that somebody else asked for (SoD-09).
BANK_DETAILS_MANAGE: Final = "procurement.bank_details.manage"
# Asking for something to be purchased, for what the grant reaches or one's own department (D-167).
REQUESTS_CREATE: Final = "procurement.requests.create"
# Asking suppliers for quotations, and writing down what they answer (D-168).
RFQS_MANAGE: Final = "procurement.rfqs.manage"
# Selecting one of the quotations.
QUOTATIONS_COMPARE: Final = "procurement.quotations.compare"
# Purchase orders, until the supplier has them. Approving one is the workflow's (D-169).
ORDERS_CREATE: Final = "procurement.orders.create"
# Writing down what suppliers deliver to the warehouses that the grant reaches, and what goes back
# to them (D-170).
RECEIPTS_CREATE: Final = "procurement.receipts.create"
# Accepting or rejecting what was delivered.
INSPECTIONS_RECORD: Final = "procurement.inspections.record"
# What suppliers bill, and what it cost to bring goods in: confidential (D-171).
SUPPLIER_INVOICES_VIEW: Final = "procurement.supplier_invoices.view"
# Entering invoices, and spreading their charges over goods.
SUPPLIER_INVOICES_MANAGE: Final = "procurement.supplier_invoices.manage"
# Deciding on invoices that don't match, and how far one may differ (SoD-05).
MATCH_EXCEPTIONS_APPROVE: Final = "procurement.match_exceptions.approve"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW),
    PermissionDefinition(SUPPLIERS_MANAGE),
    PermissionDefinition(SUPPLIERS_APPROVE),
    PermissionDefinition(PRICES_VIEW, sensitive=True),
    PermissionDefinition(BANK_DETAILS_MANAGE, sensitive=True),
    PermissionDefinition(REQUESTS_CREATE),
    PermissionDefinition(RFQS_MANAGE),
    PermissionDefinition(QUOTATIONS_COMPARE),
    PermissionDefinition(ORDERS_CREATE),
    PermissionDefinition(RECEIPTS_CREATE),
    PermissionDefinition(INSPECTIONS_RECORD),
    PermissionDefinition(SUPPLIER_INVOICES_VIEW, sensitive=True),
    PermissionDefinition(SUPPLIER_INVOICES_MANAGE),
    PermissionDefinition(MATCH_EXCEPTIONS_APPROVE, sensitive=True),
)

# Off until the owner signs Phase 6 off (MODULE_REGISTRY §5).
MODULE_FLAG: Final = FeatureFlagDefinition("module.procurement", default=False)
