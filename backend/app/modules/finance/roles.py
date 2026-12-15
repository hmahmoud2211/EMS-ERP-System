"""The types of account each role may stand for (ACCOUNTING_RULES §2)."""

from collections.abc import Mapping
from typing import Final

from app.modules.finance.enums import AccountRole, AccountType

_ASSET = (AccountType.ASSET,)
_LIABILITY = (AccountType.LIABILITY,)
_INCOME = (AccountType.INCOME,)
_EXPENSE = (AccountType.EXPENSE,)
# One account may take both the gains and the losses.
_RESULT = (AccountType.INCOME, AccountType.EXPENSE)

ROLE_TYPES: Final[Mapping[AccountRole, tuple[AccountType, ...]]] = {
    AccountRole.RECEIVABLE: _ASSET,
    AccountRole.RETENTION_RECEIVABLE: _ASSET,
    AccountRole.CUSTOMER_ADVANCES: _LIABILITY,
    AccountRole.PAYABLE: _LIABILITY,
    AccountRole.GRNI: _LIABILITY,
    AccountRole.INVENTORY: _ASSET,
    AccountRole.PROJECT_COST: _EXPENSE,
    AccountRole.WIP: _ASSET,
    AccountRole.REVENUE_PROJECTS: _INCOME,
    AccountRole.REVENUE_SERVICES: _INCOME,
    AccountRole.REVENUE_PRODUCTS: _INCOME,
    AccountRole.INPUT_TAX: _ASSET,
    AccountRole.OUTPUT_TAX: _LIABILITY,
    AccountRole.SALARY_EXPENSE: _EXPENSE,
    AccountRole.NET_PAY_PAYABLE: _LIABILITY,
    AccountRole.PAYROLL_TAX_PAYABLE: _LIABILITY,
    AccountRole.SOCIAL_INSURANCE_PAYABLE: _LIABILITY,
    AccountRole.EMPLOYEE_LOANS: _ASSET,
    AccountRole.EMPLOYEE_PAYABLE: _LIABILITY,
    AccountRole.BANK: _ASSET,
    AccountRole.CASH: _ASSET,
    AccountRole.PETTY_CASH: _ASSET,
    AccountRole.FX_GAIN: _RESULT,
    AccountRole.FX_LOSS: _RESULT,
    AccountRole.ROUNDING: _RESULT,
    AccountRole.PRICE_VARIANCE: _RESULT,
    AccountRole.INVENTORY_ADJUSTMENT: _RESULT,
    AccountRole.DEPRECIATION_EXPENSE: _EXPENSE,
    AccountRole.ACCUMULATED_DEPRECIATION: _ASSET,
    AccountRole.FIXED_ASSETS: _ASSET,
    AccountRole.OPENING_BALANCE_EQUITY: (AccountType.EQUITY,),
}
