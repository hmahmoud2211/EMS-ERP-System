"""Routers of the procurement module, mounted under /api/v1."""

from app.modules.procurement.routers import (
    bank_accounts,
    categories,
    contacts,
    imports,
    invoice_actions,
    invoices,
    order_actions,
    orders,
    prices,
    quotations,
    receipts,
    requests,
    returns,
    rfq_suppliers,
    rfqs,
    suppliers,
)

ROUTERS = (
    suppliers.router,
    imports.router,
    contacts.router,
    categories.router,
    prices.router,
    bank_accounts.router,
    requests.router,
    rfqs.router,
    rfq_suppliers.router,
    quotations.router,
    orders.router,
    order_actions.router,
    receipts.router,
    returns.router,
    invoices.router,
    invoice_actions.router,
)
