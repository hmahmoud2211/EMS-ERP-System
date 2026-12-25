"""The synthetic organization's books (D-095): labelled, and an example only.

EMS's own chart of accounts comes from its accountant (Q-003). No exchange rate and no tax rate is
here: rates are never invented.
"""

from dataclasses import dataclass
from typing import Final

from app.modules.finance.enums import AccountRole as Role
from app.modules.finance.enums import AccountSubtype as Subtype
from app.modules.finance.enums import AccountType
from app.shared.services.postings import JournalType

# (code, English name, Arabic name, the code of the one above it)
COST_CENTERS: Final = (
    ("SYN-CC-1", "Synthetic Overheads", "المصروفات العامة التجريبية", None),
    ("SYN-CC-MGT", "Synthetic Management Costs", "تكاليف الإدارة التجريبية", "SYN-CC-1"),
    ("SYN-CC-SAL", "Synthetic Sales Costs", "تكاليف المبيعات التجريبية", "SYN-CC-1"),
    ("SYN-CC-ENG", "Synthetic Engineering Costs", "تكاليف الهندسة التجريبية", None),
    ("SYN-CC-OPS", "Synthetic Field Costs", "تكاليف العمل الميداني التجريبية", None),
)
# The usual cost center of each department, by code.
DEPARTMENT_COST_CENTERS: Final = {
    "SYN-MGT": "SYN-CC-MGT",
    "SYN-ENG": "SYN-CC-ENG",
    "SYN-AUT": "SYN-CC-ENG",
    "SYN-HR": "SYN-CC-MGT",
    "SYN-FIN": "SYN-CC-MGT",
    "SYN-PRC": "SYN-CC-MGT",
    "SYN-OPS": "SYN-CC-OPS",
    "SYN-IT": "SYN-CC-MGT",
    "SYN-SALES": "SYN-CC-SAL",
}


@dataclass(frozen=True)
class Postable:
    code: str
    name_en: str
    name_ar: str
    subtype: Subtype
    role: Role | None = None


@dataclass(frozen=True)
class Group:
    """A type's accounts, under one that takes no entries itself."""

    account_type: AccountType
    code: str
    name_en: str
    name_ar: str
    accounts: tuple[Postable, ...]


ASSETS: Final = Group(
    AccountType.ASSET,
    "SYN-1000",
    "Synthetic assets",
    "الأصول التجريبية",
    (
        Postable("SYN-1010", "Synthetic bank account", "حساب بنكي تجريبي", Subtype.BANK, Role.BANK),
        Postable("SYN-1020", "Synthetic cash", "نقدية تجريبية", Subtype.CASH, Role.CASH),
        Postable(
            "SYN-1030", "Synthetic petty cash", "عهدة نقدية تجريبية", Subtype.CASH, Role.PETTY_CASH
        ),
        Postable(
            "SYN-1110",
            "Synthetic customer receivables",
            "ذمم عملاء تجريبية",
            Subtype.RECEIVABLE,
            Role.RECEIVABLE,
        ),
        Postable(
            "SYN-1120",
            "Synthetic customer retentions",
            "محتجزات لدى العملاء تجريبية",
            Subtype.RECEIVABLE,
            Role.RETENTION_RECEIVABLE,
        ),
        Postable(
            "SYN-1130",
            "Synthetic employee loans",
            "سلف موظفين تجريبية",
            Subtype.OTHER_ASSET,
            Role.EMPLOYEE_LOANS,
        ),
        Postable(
            "SYN-1210", "Synthetic inventory", "مخزون تجريبي", Subtype.INVENTORY, Role.INVENTORY
        ),
        Postable(
            "SYN-1220",
            "Synthetic work in progress",
            "أعمال تحت التنفيذ تجريبية",
            Subtype.WORK_IN_PROGRESS,
            Role.WIP,
        ),
        Postable(
            "SYN-1310",
            "Synthetic recoverable tax",
            "ضريبة مستردة تجريبية",
            Subtype.TAX_RECEIVABLE,
            Role.INPUT_TAX,
        ),
        Postable(
            "SYN-1410",
            "Synthetic fixed assets",
            "أصول ثابتة تجريبية",
            Subtype.FIXED_ASSET,
            Role.FIXED_ASSETS,
        ),
        Postable(
            "SYN-1420",
            "Synthetic accumulated depreciation",
            "مجمع إهلاك تجريبي",
            Subtype.ACCUMULATED_DEPRECIATION,
            Role.ACCUMULATED_DEPRECIATION,
        ),
    ),
)
LIABILITIES: Final = Group(
    AccountType.LIABILITY,
    "SYN-2000",
    "Synthetic liabilities",
    "الالتزامات التجريبية",
    (
        Postable(
            "SYN-2010",
            "Synthetic supplier payables",
            "ذمم موردين تجريبية",
            Subtype.PAYABLE,
            Role.PAYABLE,
        ),
        Postable(
            "SYN-2020",
            "Synthetic goods received, not invoiced",
            "بضاعة مستلمة غير مفوترة تجريبية",
            Subtype.OTHER_LIABILITY,
            Role.GRNI,
        ),
        Postable(
            "SYN-2030",
            "Synthetic customer advances",
            "دفعات مقدمة من عملاء تجريبية",
            Subtype.CUSTOMER_ADVANCE,
            Role.CUSTOMER_ADVANCES,
        ),
        Postable(
            "SYN-2110",
            "Synthetic tax payable",
            "ضريبة مستحقة تجريبية",
            Subtype.TAX_PAYABLE,
            Role.OUTPUT_TAX,
        ),
        Postable(
            "SYN-2210",
            "Synthetic net pay payable",
            "صافي رواتب مستحقة تجريبية",
            Subtype.PAYROLL_PAYABLE,
            Role.NET_PAY_PAYABLE,
        ),
        Postable(
            "SYN-2220",
            "Synthetic payroll tax payable",
            "ضريبة رواتب مستحقة تجريبية",
            Subtype.PAYROLL_PAYABLE,
            Role.PAYROLL_TAX_PAYABLE,
        ),
        Postable(
            "SYN-2230",
            "Synthetic social insurance payable",
            "تأمينات اجتماعية مستحقة تجريبية",
            Subtype.PAYROLL_PAYABLE,
            Role.SOCIAL_INSURANCE_PAYABLE,
        ),
        Postable(
            "SYN-2240",
            "Synthetic employee claims payable",
            "مطالبات موظفين مستحقة تجريبية",
            Subtype.OTHER_LIABILITY,
            Role.EMPLOYEE_PAYABLE,
        ),
    ),
)
EQUITY: Final = Group(
    AccountType.EQUITY,
    "SYN-3000",
    "Synthetic equity",
    "حقوق الملكية التجريبية",
    (
        Postable("SYN-3010", "Synthetic capital", "رأس مال تجريبي", Subtype.CAPITAL),
        Postable(
            "SYN-3020",
            "Synthetic retained earnings",
            "أرباح مرحلة تجريبية",
            Subtype.RETAINED_EARNINGS,
        ),
        Postable(
            "SYN-3030",
            "Synthetic opening balances",
            "أرصدة افتتاحية تجريبية",
            Subtype.OPENING_BALANCE,
            Role.OPENING_BALANCE_EQUITY,
        ),
    ),
)
INCOME: Final = Group(
    AccountType.INCOME,
    "SYN-4000",
    "Synthetic income",
    "الإيرادات التجريبية",
    (
        Postable(
            "SYN-4010",
            "Synthetic project revenue",
            "إيرادات مشروعات تجريبية",
            Subtype.REVENUE,
            Role.REVENUE_PROJECTS,
        ),
        Postable(
            "SYN-4020",
            "Synthetic service revenue",
            "إيرادات خدمات تجريبية",
            Subtype.REVENUE,
            Role.REVENUE_SERVICES,
        ),
        Postable(
            "SYN-4030",
            "Synthetic product revenue",
            "إيرادات منتجات تجريبية",
            Subtype.REVENUE,
            Role.REVENUE_PRODUCTS,
        ),
        Postable(
            "SYN-4110",
            "Synthetic exchange gains",
            "أرباح فروق عملة تجريبية",
            Subtype.OTHER_INCOME,
            Role.FX_GAIN,
        ),
    ),
)
EXPENSES: Final = Group(
    AccountType.EXPENSE,
    "SYN-5000",
    "Synthetic expenses",
    "المصروفات التجريبية",
    (
        Postable(
            "SYN-5010",
            "Synthetic project costs",
            "تكاليف مشروعات تجريبية",
            Subtype.COST_OF_SALES,
            Role.PROJECT_COST,
        ),
        Postable(
            "SYN-5020",
            "Synthetic price differences",
            "فروق أسعار شراء تجريبية",
            Subtype.COST_OF_SALES,
            Role.PRICE_VARIANCE,
        ),
        Postable(
            "SYN-5030",
            "Synthetic stock differences",
            "فروق جرد تجريبية",
            Subtype.COST_OF_SALES,
            Role.INVENTORY_ADJUSTMENT,
        ),
        Postable(
            "SYN-5110",
            "Synthetic salaries",
            "رواتب تجريبية",
            Subtype.PAYROLL_EXPENSE,
            Role.SALARY_EXPENSE,
        ),
        Postable(
            "SYN-5120",
            "Synthetic office expenses",
            "مصروفات مكتبية تجريبية",
            Subtype.OPERATING_EXPENSE,
        ),
        Postable(
            "SYN-5210",
            "Synthetic depreciation",
            "إهلاك تجريبي",
            Subtype.DEPRECIATION,
            Role.DEPRECIATION_EXPENSE,
        ),
        Postable(
            "SYN-5310",
            "Synthetic exchange losses",
            "خسائر فروق عملة تجريبية",
            Subtype.OTHER_EXPENSE,
            Role.FX_LOSS,
        ),
        Postable(
            "SYN-5320",
            "Synthetic rounding differences",
            "فروق تقريب تجريبية",
            Subtype.OTHER_EXPENSE,
            Role.ROUNDING,
        ),
    ),
)
CHART: Final = (ASSETS, LIABILITIES, EQUITY, INCOME, EXPENSES)

# (code, English name, Arabic name, type): each type's only journal, so its default one.
JOURNALS: Final = (
    ("SYN-GEN", "Synthetic general journal", "اليومية العامة التجريبية", JournalType.GENERAL),
    ("SYN-SAL", "Synthetic sales journal", "يومية المبيعات التجريبية", JournalType.SALES),
    ("SYN-PUR", "Synthetic purchase journal", "يومية المشتريات التجريبية", JournalType.PURCHASE),
    ("SYN-CSH", "Synthetic cash journal", "يومية النقدية التجريبية", JournalType.CASH),
    ("SYN-BNK", "Synthetic bank journal", "يومية البنك التجريبية", JournalType.BANK),
    ("SYN-PAY", "Synthetic payroll journal", "يومية الرواتب التجريبية", JournalType.PAYROLL),
    ("SYN-INV", "Synthetic inventory journal", "يومية المخزون التجريبية", JournalType.INVENTORY),
    (
        "SYN-DEP",
        "Synthetic depreciation journal",
        "يومية الإهلاك التجريبية",
        JournalType.DEPRECIATION,
    ),
)
