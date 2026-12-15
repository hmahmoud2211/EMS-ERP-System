"""Enumerations of the finance module, stored as varchar with CHECK constraints."""

from collections.abc import Mapping
from enum import StrEnum
from typing import Final


class AccountType(StrEnum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    INCOME = "income"
    EXPENSE = "expense"


class AccountSubtype(StrEnum):
    """What an account is for, within its type."""

    RECEIVABLE = "receivable"
    BANK = "bank"
    CASH = "cash"
    INVENTORY = "inventory"
    WORK_IN_PROGRESS = "work_in_progress"
    FIXED_ASSET = "fixed_asset"
    ACCUMULATED_DEPRECIATION = "accumulated_depreciation"
    TAX_RECEIVABLE = "tax_receivable"
    OTHER_ASSET = "other_asset"
    PAYABLE = "payable"
    CUSTOMER_ADVANCE = "customer_advance"
    TAX_PAYABLE = "tax_payable"
    PAYROLL_PAYABLE = "payroll_payable"
    LOAN = "loan"
    OTHER_LIABILITY = "other_liability"
    CAPITAL = "capital"
    RETAINED_EARNINGS = "retained_earnings"
    OPENING_BALANCE = "opening_balance"
    OTHER_EQUITY = "other_equity"
    REVENUE = "revenue"
    OTHER_INCOME = "other_income"
    COST_OF_SALES = "cost_of_sales"
    OPERATING_EXPENSE = "operating_expense"
    PAYROLL_EXPENSE = "payroll_expense"
    DEPRECIATION = "depreciation"
    OTHER_EXPENSE = "other_expense"


# The subtypes each type allows.
SUBTYPES: Final[Mapping[AccountType, tuple[AccountSubtype, ...]]] = {
    AccountType.ASSET: (
        AccountSubtype.RECEIVABLE,
        AccountSubtype.BANK,
        AccountSubtype.CASH,
        AccountSubtype.INVENTORY,
        AccountSubtype.WORK_IN_PROGRESS,
        AccountSubtype.FIXED_ASSET,
        AccountSubtype.ACCUMULATED_DEPRECIATION,
        AccountSubtype.TAX_RECEIVABLE,
        AccountSubtype.OTHER_ASSET,
    ),
    AccountType.LIABILITY: (
        AccountSubtype.PAYABLE,
        AccountSubtype.CUSTOMER_ADVANCE,
        AccountSubtype.TAX_PAYABLE,
        AccountSubtype.PAYROLL_PAYABLE,
        AccountSubtype.LOAN,
        AccountSubtype.OTHER_LIABILITY,
    ),
    AccountType.EQUITY: (
        AccountSubtype.CAPITAL,
        AccountSubtype.RETAINED_EARNINGS,
        AccountSubtype.OPENING_BALANCE,
        AccountSubtype.OTHER_EQUITY,
    ),
    AccountType.INCOME: (AccountSubtype.REVENUE, AccountSubtype.OTHER_INCOME),
    AccountType.EXPENSE: (
        AccountSubtype.COST_OF_SALES,
        AccountSubtype.OPERATING_EXPENSE,
        AccountSubtype.PAYROLL_EXPENSE,
        AccountSubtype.DEPRECIATION,
        AccountSubtype.OTHER_EXPENSE,
    ),
}


class AccountRole(StrEnum):
    """What postings call an account by, never by its code (ACCOUNTING_RULES §2)."""

    RECEIVABLE = "receivable"
    RETENTION_RECEIVABLE = "retention_receivable"
    CUSTOMER_ADVANCES = "customer_advances"
    PAYABLE = "payable"
    GRNI = "grni"
    INVENTORY = "inventory"
    PROJECT_COST = "project_cost"
    WIP = "wip"
    REVENUE_PROJECTS = "revenue_projects"
    REVENUE_SERVICES = "revenue_services"
    REVENUE_PRODUCTS = "revenue_products"
    INPUT_TAX = "input_tax"
    OUTPUT_TAX = "output_tax"
    SALARY_EXPENSE = "salary_expense"
    NET_PAY_PAYABLE = "net_pay_payable"
    PAYROLL_TAX_PAYABLE = "payroll_tax_payable"
    SOCIAL_INSURANCE_PAYABLE = "social_insurance_payable"
    EMPLOYEE_LOANS = "employee_loans"
    EMPLOYEE_PAYABLE = "employee_payable"
    BANK = "bank"
    CASH = "cash"
    PETTY_CASH = "petty_cash"
    FX_GAIN = "fx_gain"
    FX_LOSS = "fx_loss"
    ROUNDING = "rounding"
    PRICE_VARIANCE = "price_variance"
    INVENTORY_ADJUSTMENT = "inventory_adjustment"
    DEPRECIATION_EXPENSE = "depreciation_expense"
    ACCUMULATED_DEPRECIATION = "accumulated_depreciation"
    FIXED_ASSETS = "fixed_assets"
    OPENING_BALANCE_EQUITY = "opening_balance_equity"


class PeriodStatus(StrEnum):
    OPEN = "open"
    # No posting, until someone unlocks it.
    LOCKED = "locked"
    # For good, by the year-end close (Phase 7).
    CLOSED = "closed"


class EntryStatus(StrEnum):
    DRAFT = "draft"
    POSTED = "posted"
    # Another entry undoes it. Both stay in the ledger.
    REVERSED = "reversed"


class PartnerKind(StrEnum):
    CUSTOMER = "customer"
    SUPPLIER = "supplier"
    EMPLOYEE = "employee"
