"""Permissions of the `finance` module (PERMISSIONS §4.3, D-095).

Their descriptions are `permissions.finance.*` in the module's catalogs. The ledger is the whole
organization's, so no grant of finance has a narrower scope. `finance.accounts.manage` covers the
chart of accounts, the account roles, and the journals. Phase 7 adds the permissions for invoices,
payments, tax codes, and reports with their records.
"""

from typing import Final

from app.core.permissions import PermissionDefinition
from app.shared.services.configuration import FeatureFlagDefinition

MODULE_ID: Final = "finance"

VIEW: Final = "finance.view"
ACCOUNTS_VIEW: Final = "finance.accounts.view"
ACCOUNTS_MANAGE: Final = "finance.accounts.manage"
FISCAL_YEARS_MANAGE: Final = "finance.fiscal_years.manage"
PERIODS_LOCK: Final = "finance.periods.lock"
EXCHANGE_RATES_MANAGE: Final = "finance.exchange_rates.manage"
ENTRIES_VIEW: Final = "finance.journal_entries.view"
ENTRIES_CREATE: Final = "finance.journal_entries.create"
ENTRIES_POST: Final = "finance.journal_entries.post"
ENTRIES_REVERSE: Final = "finance.journal_entries.reverse"
ANALYTIC_ACCOUNTS_VIEW: Final = "finance.analytic_accounts.view"
SETTINGS_MANAGE: Final = "finance.settings.manage"

PERMISSIONS: Final = (
    PermissionDefinition(VIEW, scoped=False),
    PermissionDefinition(ACCOUNTS_VIEW, scoped=False),
    PermissionDefinition(ACCOUNTS_MANAGE, scoped=False),
    PermissionDefinition(FISCAL_YEARS_MANAGE, scoped=False),
    PermissionDefinition(PERIODS_LOCK, scoped=False, sensitive=True),
    PermissionDefinition(EXCHANGE_RATES_MANAGE, scoped=False),
    PermissionDefinition(ENTRIES_VIEW, scoped=False),
    PermissionDefinition(ENTRIES_CREATE, scoped=False),
    PermissionDefinition(ENTRIES_POST, scoped=False),
    PermissionDefinition(ENTRIES_REVERSE, scoped=False),
    PermissionDefinition(ANALYTIC_ACCOUNTS_VIEW, scoped=False),
    PermissionDefinition(SETTINGS_MANAGE, scoped=False, sensitive=True),
)

MODULE_FLAG: Final = FeatureFlagDefinition("module.finance", default=False)
