"""The synthetic demo organization (Rule §24: synthetic, labelled data only; D-075).

Every code starts with `SYN-`, every English name says "Synthetic", and every email is at the
reserved `.example` domain, so no record can be mistaken for real data.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Final

EMAIL_DOMAIN: Final = "ems-demo.example"
JOINED_ON: Final = date(2026, 1, 4)

ORGANIZATION: Final = {
    "code": "SYN-DEMO",
    "legal_name_en": "Synthetic Demo Engineering Co. (synthetic data)",
    "legal_name_ar": "شركة الهندسة التجريبية (بيانات تجريبية)",
    "country_code": "EG",
    "base_currency_code": "EGP",
    "timezone": "Africa/Cairo",
    "default_locale": "ar",
    "fiscal_year_start_month": 1,
}

# (code, English name, Arabic name, headquarters)
BRANCHES: Final = (
    ("SYN-HQ", "Synthetic Head Office", "المقر الرئيسي التجريبي", True),
    ("SYN-ALX", "Synthetic Alexandria Branch", "فرع الإسكندرية التجريبي", False),
)
# (code, English name, Arabic name, branch, parent department)
DEPARTMENTS: Final = (
    ("SYN-MGT", "Synthetic Management", "الإدارة التجريبية", "SYN-HQ", None),
    ("SYN-ENG", "Synthetic Engineering", "الهندسة التجريبية", "SYN-HQ", None),
    ("SYN-AUT", "Synthetic Automation", "الأتمتة التجريبية", "SYN-HQ", "SYN-ENG"),
    ("SYN-HR", "Synthetic Human Resources", "الموارد البشرية التجريبية", "SYN-HQ", None),
    ("SYN-FIN", "Synthetic Finance", "المالية التجريبية", "SYN-HQ", None),
    ("SYN-OPS", "Synthetic Field Operations", "العمليات الميدانية التجريبية", "SYN-ALX", None),
    ("SYN-IT", "Synthetic Information Technology", "تقنية المعلومات التجريبية", "SYN-HQ", None),
    ("SYN-SALES", "Synthetic Sales", "المبيعات التجريبية", "SYN-HQ", None),
    ("SYN-PRC", "Synthetic Procurement", "المشتريات التجريبية", "SYN-HQ", None),
)
# A client's plant, of no branch. Its coordinates are round numbers, not those of any real site.
LOCATION: Final = {
    "code": "SYN-PLANT",
    "name_en": "Synthetic Client Plant",
    "name_ar": "محطة عميل تجريبية",
    "latitude": "30.000000",
    "longitude": "31.000000",
    "radius_meters": 300,
}
# (code, English name, Arabic name, department)
TEAMS: Final = (
    ("SYN-SCADA", "Synthetic SCADA Team", "فريق سكادا التجريبي", "SYN-AUT"),
    ("SYN-FIELD", "Synthetic Field Service Team", "فريق الخدمة الميدانية التجريبي", "SYN-OPS"),
)
# (code, English title, Arabic title, department)
POSITIONS: Final = (
    ("SYN-GM", "Synthetic General Manager", "مدير عام تجريبي", "SYN-MGT"),
    ("SYN-ENGM", "Synthetic Engineering Manager", "مدير هندسة تجريبي", "SYN-ENG"),
    ("SYN-AUTE", "Synthetic Automation Engineer", "مهندس أتمتة تجريبي", "SYN-AUT"),
    ("SYN-HRM", "Synthetic HR Manager", "مدير موارد بشرية تجريبي", "SYN-HR"),
    ("SYN-HRO", "Synthetic HR Officer", "أخصائي موارد بشرية تجريبي", "SYN-HR"),
    ("SYN-FINM", "Synthetic Finance Manager", "مدير مالي تجريبي", "SYN-FIN"),
    ("SYN-ACC", "Synthetic Accountant", "محاسب تجريبي", "SYN-FIN"),
    ("SYN-TECH", "Synthetic Field Technician", "فني ميداني تجريبي", "SYN-OPS"),
    ("SYN-ITA", "Synthetic IT Administrator", "مسؤول تقنية معلومات تجريبي", "SYN-IT"),
    ("SYN-SALM", "Synthetic Sales Manager", "مدير مبيعات تجريبي", "SYN-SALES"),
    ("SYN-SALE", "Synthetic Sales Engineer", "مهندس مبيعات تجريبي", "SYN-SALES"),
    ("SYN-PRCM", "Synthetic Procurement Manager", "مدير مشتريات تجريبي", "SYN-PRC"),
    ("SYN-PRCO", "Synthetic Purchasing Officer", "مسؤول مشتريات تجريبي", "SYN-PRC"),
)
# The only work calendar, so the default one. Its week is an example, not a rule: the organization
# sets its own, and enters the holidays (A-003).
WORKING_WEEK: Final = {
    "name_en": "Synthetic working week",
    "name_ar": "أسبوع عمل تجريبي",
    # Sunday to Thursday (ISO: Monday is 1, Sunday is 7).
    "days": [
        {"weekday": day, "start_time": "09:00", "end_time": "17:00"} for day in (7, 1, 2, 3, 4)
    ],
}
# (code, English name, Arabic name, whether a contract of the type needs the day it ends). Examples
# too, as the periods below are: neither says what any law requires.
EMPLOYMENT_TYPES: Final = (
    ("SYN-PERM", "Synthetic permanent", "دائم تجريبي", False),
    ("SYN-FIXED", "Synthetic fixed term", "محدد المدة تجريبي", True),
    ("SYN-INTERN", "Synthetic internship", "تدريب تجريبي", True),
)
PERMANENT: Final = {"employment_type": "SYN-PERM", "notice_days": 60}
FIXED_TERM: Final = {
    "employment_type": "SYN-FIXED",
    "ends_on": date(2027, 1, 3),
    "probation_ends_on": date(2026, 4, 3),
    "notice_days": 30,
}


@dataclass(frozen=True)
class Role:
    """A template assigned over the organization, or over one department."""

    template: str
    department: str | None = None


@dataclass(frozen=True)
class Person:
    code: str
    email: str  # The local part; the domain is EMAIL_DOMAIN.
    name_en: str
    name_ar: str
    branch: str
    department: str
    position: str
    team: str | None = None
    manager: str | None = None
    head: bool = False
    lead: bool = False
    roles: tuple[Role, ...] = field(default_factory=tuple)
    contract: Mapping[str, Any] = field(default_factory=lambda: PERMANENT)


# Managers come before their reports.
PEOPLE: Final = (
    Person(
        "SYN-E001",
        "general.manager",
        "Synthetic General Manager",
        "مدير عام تجريبي",
        "SYN-HQ",
        "SYN-MGT",
        "SYN-GM",
        head=True,
        roles=(Role("general_manager"),),
    ),
    Person(
        "SYN-E002",
        "engineering.manager",
        "Synthetic Engineering Manager",
        "مدير هندسة تجريبي",
        "SYN-HQ",
        "SYN-ENG",
        "SYN-ENGM",
        manager="SYN-E001",
        head=True,
        # With the warehouse too: somebody else than its keeper approves adjustments (SoD-08).
        roles=(Role("department_manager", "SYN-ENG"), Role("warehouse_manager")),
    ),
    Person(
        "SYN-E003",
        "automation.lead",
        "Synthetic Automation Lead",
        "قائد أتمتة تجريبي",
        "SYN-HQ",
        "SYN-AUT",
        "SYN-AUTE",
        team="SYN-SCADA",
        manager="SYN-E002",
        lead=True,
        roles=(Role("warehouse_keeper"), Role("project_manager")),
    ),
    Person(
        "SYN-E004",
        "automation.engineer",
        "Synthetic Automation Engineer",
        "مهندس أتمتة تجريبي",
        "SYN-HQ",
        "SYN-AUT",
        "SYN-AUTE",
        team="SYN-SCADA",
        manager="SYN-E003",
    ),
    Person(
        "SYN-E005",
        "hr.manager",
        "Synthetic HR Manager",
        "مدير موارد بشرية تجريبي",
        "SYN-HQ",
        "SYN-HR",
        "SYN-HRM",
        manager="SYN-E001",
        head=True,
        roles=(Role("hr_manager"),),
    ),
    Person(
        "SYN-E006",
        "hr.officer",
        "Synthetic HR Officer",
        "أخصائي موارد بشرية تجريبي",
        "SYN-HQ",
        "SYN-HR",
        "SYN-HRO",
        manager="SYN-E005",
        roles=(Role("hr_officer"),),
    ),
    Person(
        "SYN-E007",
        "finance.manager",
        "Synthetic Finance Manager",
        "مدير مالي تجريبي",
        "SYN-HQ",
        "SYN-FIN",
        "SYN-FINM",
        manager="SYN-E001",
        head=True,
        roles=(Role("finance_manager"),),
    ),
    # The second person that posting a journal entry needs (SoD-02).
    Person(
        "SYN-E009",
        "accountant",
        "Synthetic Accountant",
        "محاسب تجريبي",
        "SYN-HQ",
        "SYN-FIN",
        "SYN-ACC",
        manager="SYN-E007",
        roles=(Role("accountant"),),
    ),
    Person(
        "SYN-E008",
        "field.technician",
        "Synthetic Field Technician",
        "فني ميداني تجريبي",
        "SYN-ALX",
        "SYN-OPS",
        "SYN-TECH",
        team="SYN-FIELD",
        manager="SYN-E001",
        contract=FIXED_TERM,
    ),
    Person(
        "SYN-E010",
        "it.administrator",
        "Synthetic IT Administrator",
        "مسؤول تقنية معلومات تجريبي",
        "SYN-HQ",
        "SYN-IT",
        "SYN-ITA",
        manager="SYN-E001",
        head=True,
        roles=(Role("it_admin"),),
    ),
    Person(
        "SYN-E011",
        "sales.manager",
        "Synthetic Sales Manager",
        "مدير مبيعات تجريبي",
        "SYN-HQ",
        "SYN-SALES",
        "SYN-SALM",
        manager="SYN-E001",
        head=True,
        roles=(Role("sales_manager"),),
    ),
    Person(
        "SYN-E012",
        "sales.engineer",
        "Synthetic Sales Engineer",
        "مهندس مبيعات تجريبي",
        "SYN-HQ",
        "SYN-SALES",
        "SYN-SALE",
        manager="SYN-E011",
        roles=(Role("sales_engineer"),),
    ),
    Person(
        "SYN-E013",
        "procurement.manager",
        "Synthetic Procurement Manager",
        "مدير مشتريات تجريبي",
        "SYN-HQ",
        "SYN-PRC",
        "SYN-PRCM",
        manager="SYN-E001",
        head=True,
        roles=(Role("procurement_manager"),),
    ),
    # Who makes an order doesn't approve it (SoD-05).
    Person(
        "SYN-E014",
        "purchasing.officer",
        "Synthetic Purchasing Officer",
        "مسؤول مشتريات تجريبي",
        "SYN-HQ",
        "SYN-PRC",
        "SYN-PRCO",
        manager="SYN-E013",
        roles=(Role("purchasing_officer"),),
    ),
)
