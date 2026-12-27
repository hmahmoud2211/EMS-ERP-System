"""The seeded roles: the system role and 22 templates, with their Phase 1 grants (PERMISSIONS §5).

The table below is written out from PERMISSIONS §5, independently of the migration that seeds the
roles, so a change to either one fails here until both agree.
"""

from typing import Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.main import build_registry
from app.modules.access.models import Role, RolePermission

ORG: Final = "organization"
ALL: Final = "all"

USERS_ADMIN: Final = (
    "users.view",
    "users.create",
    "users.update",
    "users.suspend",
    "users.unlock",
    "users.sessions.revoke",
    "users.reset_mfa",
)
ACCESS_READ: Final = ("access.permissions.view", "access.roles.view", "access.assignments.view")
STRUCTURE_ADMIN: Final = (
    "organizations.view",
    "organizations.update",
    "organizations.branches.manage",
    "organizations.departments.manage",
    "organizations.teams.manage",
    "organizations.positions.manage",
)
COST_CENTERS: Final = "organizations.cost_centers.manage"
FINANCE_VIEWS: Final = (
    "finance.view",
    "finance.accounts.view",
    "finance.analytic_accounts.view",
    "finance.journal_entries.view",
)
# What the accountant does daily. Reversing, locking, and the setup are the finance manager's.
LEDGER_WRITES: Final = (
    "finance.journal_entries.create",
    "finance.journal_entries.post",
    "finance.exchange_rates.manage",
)
STAFF_ADMIN: Final = (
    "employees.directory.view",
    "employees.view",
    "employees.create",
    "employees.update",
)
ATTENDANCE_VIEW: Final = "attendance.view"
ATTENDANCE_RECORDS: Final = "attendance.records.manage"
LEAVE_VIEWS: Final = ("leave.view", "leave.calendar.view")
INVENTORY_VIEW: Final = "inventory.view"
PROCUREMENT_VIEW: Final = "procurement.view"
SUPPLIER_PRICES: Final = "procurement.prices.view"
SUPPLIERS_MANAGE: Final = "procurement.suppliers.manage"
SUPPLIERS_APPROVE: Final = "procurement.suppliers.approve"
SUPPLIER_BANK_DETAILS: Final = "procurement.bank_details.manage"
ASKS_FOR_PURCHASES: Final = "procurement.requests.create"
RFQS_MANAGE: Final = "procurement.rfqs.manage"
QUOTATIONS_COMPARE: Final = "procurement.quotations.compare"
ORDERS_CREATE: Final = "procurement.orders.create"
RECEIVES: Final = "procurement.receipts.create"
INSPECTS: Final = "procurement.inspections.record"
SEES_INVOICES: Final = "procurement.supplier_invoices.view"
ENTERS_INVOICES: Final = "procurement.supplier_invoices.manage"
DECIDES_ON_INVOICES: Final = "procurement.match_exceptions.approve"
STOCK_COSTS: Final = "inventory.valuation.view"
LEAVE_REQUESTS: Final = "leave.requests.manage"
TIMESHEETS_VIEW: Final = "timesheets.view"
SERVICES_VIEW: Final = "employee_services.view"
SERVICES_FULFIL: Final = "employee_services.requests.fulfil"
ANNOUNCES: Final = "communication.announcements.publish"
CRM_VIEW: Final = "crm.view"
CRM_ACTIVITIES: Final = "crm.activities.manage"
CRM_WRITES: Final = (CRM_VIEW, "crm.create", "crm.update")
SALES_VIEW: Final = "sales.view"
SALES_COSTS: Final = (SALES_VIEW, "sales.quotations.cost_view")
SALES_WRITES: Final = (*SALES_COSTS, "sales.create", "sales.update")
# Tenders and customer contracts, as in PERMISSIONS §6.3: handing a tender in is its "A" (D-129);
# approving a contract is the workflow's, so no template holds an "A" for contracts (D-130).
TENDERS_VIEW: Final = "tenders.view"
TENDERS_DECIDE: Final = (TENDERS_VIEW, "tenders.submit")
TENDERS_WRITES: Final = (
    TENDERS_VIEW,
    "tenders.create",
    "tenders.update",
    "tenders.documents.manage",
)
TENDERS_ALL: Final = (*TENDERS_WRITES, "tenders.delete", "tenders.submit")
DEALS_VIEW: Final = "contracts.view"
DEALS_COSTS: Final = (DEALS_VIEW, "contracts.financials.view")
DEALS_ALL: Final = (
    *DEALS_COSTS,
    "contracts.create",
    "contracts.update",
    "contracts.delete",
    "contracts.variations.manage",
    "contracts.amendments.manage",
)
# Projects, as in PERMISSIONS §6.3 (D-135). At the `project` scope: those somebody works on.
PROJECTS_VIEW: Final = "projects.view"
PROJECTS_COSTS: Final = (PROJECTS_VIEW, "projects.costs.view", "projects.budgets.view")
PROJECTS_RUN: Final = (
    *PROJECTS_COSTS,
    "projects.create",
    "projects.update",
    "projects.members.manage",
    "projects.tasks.manage",
    "projects.budgets.manage",
)
CONTRACTS_VIEW: Final = "employees.contracts.view"
CONTRACTS_MANAGE: Final = "employees.contracts.manage"
RESTRICTED_PROFILE_VIEWS: Final = (
    "employees.personal_details.view",
    "employees.national_id.view",
    "employees.bank_accounts.view",
)
AUDIT_VIEWS: Final = ("audit.view", "audit.security_events.view", "audit.login_history.view")
SETTINGS_ADMIN: Final = (
    "settings.view",
    "settings.modules.manage",
    "settings.feature_flags.manage",
    "settings.password_policy.manage",
    "settings.branding.manage",
    "settings.sequences.manage",
)
DOCUMENT_WRITES: Final = ("documents.view", "documents.create", "documents.update")
CONFIDENTIAL: Final = "documents.confidential.view"


def at(scope: str, *codes: str) -> dict[str, str]:
    return dict.fromkeys(codes, scope)


VIEWS_STRUCTURE: Final = at(ORG, "organizations.view")
# Project roles reach their own documents.
OWN_DOCUMENTS: Final = {**VIEWS_STRUCTURE, **at("own", *DOCUMENT_WRITES)}
ADDS_OWN_DOCUMENTS: Final = {**VIEWS_STRUCTURE, **at("own", "documents.view", "documents.create")}

# Every internal template reads the calendar and the announcements as widely as the template goes,
# since neither permission has a narrower scope: each event and announcement says who sees it
# (D-093, D-111).
EVERYONE_READS: Final = ("calendar.view", "communication.announcements.view")
GROUP_WIDE: Final = frozenset({"ceo", "auditor"})

# code: (requires MFA, user type, grants besides `EVERYONE_READS`). `super_admin` is checked
# separately: it holds everything.
EXPECTED: Final[dict[str, tuple[bool, str, dict[str, str]]]] = {
    "ceo": (
        True,
        "internal",
        at(
            ALL,
            "users.view",
            "organizations.view",
            "employees.directory.view",
            "employees.view",
            CONTRACTS_VIEW,
            ATTENDANCE_VIEW,
            *LEAVE_VIEWS,
            TIMESHEETS_VIEW,
            ANNOUNCES,
            CRM_VIEW,
            INVENTORY_VIEW,
            PROCUREMENT_VIEW,
            SEES_INVOICES,
            SUPPLIERS_APPROVE,
            SUPPLIER_PRICES,
            STOCK_COSTS,
            *SALES_COSTS,
            *TENDERS_DECIDE,
            *DEALS_COSTS,
            *PROJECTS_COSTS,
            "audit.view",
            "approvals.requests.view",
            "approvals.workflows.view",
            "documents.view",
            CONFIDENTIAL,
            *FINANCE_VIEWS,
        ),
    ),
    "general_manager": (
        True,
        "internal",
        at(
            ORG,
            "users.view",
            *ACCESS_READ,
            "organizations.view",
            "employees.directory.view",
            "employees.view",
            CONTRACTS_VIEW,
            ATTENDANCE_VIEW,
            *LEAVE_VIEWS,
            TIMESHEETS_VIEW,
            ANNOUNCES,
            CRM_VIEW,
            INVENTORY_VIEW,
            PROCUREMENT_VIEW,
            SEES_INVOICES,
            SUPPLIERS_APPROVE,
            SUPPLIER_PRICES,
            STOCK_COSTS,
            *SALES_COSTS,
            *TENDERS_DECIDE,
            *DEALS_COSTS,
            *PROJECTS_COSTS,
            "audit.view",
            "settings.view",
            "approvals.requests.view",
            "approvals.workflows.view",
            *DOCUMENT_WRITES,
            CONFIDENTIAL,
            *FINANCE_VIEWS,
        ),
    ),
    "department_manager": (
        False,
        "internal",
        at(
            "department",
            "users.view",
            "organizations.view",
            "employees.view",
            ATTENDANCE_VIEW,
            *LEAVE_VIEWS,
            TIMESHEETS_VIEW,
            ANNOUNCES,
            CRM_VIEW,
            INVENTORY_VIEW,
            PROCUREMENT_VIEW,
            ASKS_FOR_PURCHASES,
            SALES_VIEW,
            TENDERS_VIEW,
            DEALS_VIEW,
            PROJECTS_VIEW,
            "approvals.requests.view",
            *DOCUMENT_WRITES,
            CONFIDENTIAL,
            "calendar.events.create",
        ),
    ),
    "hr_manager": (
        True,
        "internal",
        at(
            ORG,
            "users.view",
            "users.create",
            "users.update",
            *ACCESS_READ,
            *STRUCTURE_ADMIN,
            "organizations.locations.manage",
            *STAFF_ADMIN,
            "employees.delete",
            CONTRACTS_VIEW,
            CONTRACTS_MANAGE,
            "employees.employment_types.manage",
            "employees.skills.manage",
            *RESTRICTED_PROFILE_VIEWS,
            "employees.personal_details.manage",
            "employees.bank_accounts.manage",
            ATTENDANCE_VIEW,
            *LEAVE_VIEWS,
            TIMESHEETS_VIEW,
            "attendance.schedules.manage",
            ATTENDANCE_RECORDS,
            "attendance.policies.manage",
            "leave.types.manage",
            "leave.policies.manage",
            LEAVE_REQUESTS,
            "leave.balances.adjust",
            "leave.documents.view",
            "timesheets.activities.manage",
            "timesheets.reopen",
            SERVICES_VIEW,
            SERVICES_FULFIL,
            "employee_services.catalogue.manage",
            ANNOUNCES,
            "audit.view",
            "approvals.workflows.view",
            "approvals.delegations.manage",
            *DOCUMENT_WRITES,
            "documents.delete",
            CONFIDENTIAL,
            "documents.restricted.view",
            "calendar.events.create",
            "calendar.events.manage",
            "calendar.holidays.manage",
        ),
    ),
    "hr_officer": (
        True,
        "internal",
        {
            **at(
                ORG,
                "users.view",
                "organizations.view",
                *STAFF_ADMIN,
                CONTRACTS_VIEW,
                CONTRACTS_MANAGE,
                ATTENDANCE_VIEW,
                *LEAVE_VIEWS,
                TIMESHEETS_VIEW,
                ATTENDANCE_RECORDS,
                LEAVE_REQUESTS,
                *DOCUMENT_WRITES,
            ),
            **at("department", SERVICES_VIEW, SERVICES_FULFIL),
        },
    ),
    "finance_manager": (
        True,
        "internal",
        at(
            ORG,
            "users.view",
            "organizations.view",
            "employees.directory.view",
            TIMESHEETS_VIEW,
            "audit.view",
            "approvals.workflows.view",
            COST_CENTERS,
            *DOCUMENT_WRITES,
            CONFIDENTIAL,
            *FINANCE_VIEWS,
            *LEDGER_WRITES,
            CRM_VIEW,
            INVENTORY_VIEW,
            PROCUREMENT_VIEW,
            SEES_INVOICES,
            DECIDES_ON_INVOICES,
            SUPPLIER_PRICES,
            SUPPLIER_BANK_DETAILS,
            STOCK_COSTS,
            *SALES_COSTS,
            TENDERS_VIEW,
            *DEALS_COSTS,
            *PROJECTS_COSTS,
            "finance.accounts.manage",
            "finance.fiscal_years.manage",
            "finance.periods.lock",
            "finance.journal_entries.reverse",
        ),
    ),
    "accountant": (
        True,
        "internal",
        at(
            ORG,
            "organizations.view",
            *DOCUMENT_WRITES,
            *FINANCE_VIEWS,
            *LEDGER_WRITES,
            CRM_VIEW,
            INVENTORY_VIEW,
            PROCUREMENT_VIEW,
            SEES_INVOICES,
            STOCK_COSTS,
            SALES_VIEW,
            DEALS_VIEW,
            *PROJECTS_COSTS,
        ),
    ),
    "sales_manager": (
        False,
        "internal",
        at(
            ORG,
            "users.view",
            "organizations.view",
            *DOCUMENT_WRITES,
            INVENTORY_VIEW,
            *CRM_WRITES,
            "crm.delete",
            "crm.pipeline.manage",
            CRM_ACTIVITIES,
            *SALES_WRITES,
            "sales.delete",
            *TENDERS_ALL,
            *DEALS_ALL,
            PROJECTS_VIEW,
        ),
    ),
    "sales_engineer": (
        False,
        "internal",
        {
            **OWN_DOCUMENTS,
            **at(ORG, INVENTORY_VIEW),
            **at("own", *CRM_WRITES, CRM_ACTIVITIES, *SALES_WRITES, DEALS_VIEW, PROJECTS_VIEW),
            **at("team", *TENDERS_WRITES),
        },
    ),
    "project_manager": (
        False,
        "internal",
        {
            **OWN_DOCUMENTS,
            **at("own", "calendar.events.create"),
            **at(ORG, CRM_VIEW, SALES_VIEW, DEALS_VIEW),
            **at("project", *PROJECTS_RUN),
        },
    ),
    "project_engineer": (
        False,
        "internal",
        {**OWN_DOCUMENTS, **at("project", PROJECTS_VIEW, "projects.tasks.manage")},
    ),
    "site_engineer": (False, "internal", {**ADDS_OWN_DOCUMENTS, **at("project", PROJECTS_VIEW)}),
    "procurement_manager": (
        False,
        "internal",
        at(
            ORG,
            "organizations.view",
            *DOCUMENT_WRITES,
            DEALS_VIEW,
            PROJECTS_VIEW,
            INVENTORY_VIEW,
            PROCUREMENT_VIEW,
            SEES_INVOICES,
            ENTERS_INVOICES,
            DECIDES_ON_INVOICES,
            ASKS_FOR_PURCHASES,
            SUPPLIERS_MANAGE,
            SUPPLIERS_APPROVE,
            SUPPLIER_PRICES,
            SUPPLIER_BANK_DETAILS,
            RFQS_MANAGE,
            QUOTATIONS_COMPARE,
            ORDERS_CREATE,
            RECEIVES,
            INSPECTS,
        ),
    ),
    "purchasing_officer": (
        False,
        "internal",
        at(
            ORG,
            "organizations.view",
            *DOCUMENT_WRITES,
            INVENTORY_VIEW,
            PROJECTS_VIEW,
            PROCUREMENT_VIEW,
            SEES_INVOICES,
            ENTERS_INVOICES,
            ASKS_FOR_PURCHASES,
            SUPPLIERS_MANAGE,
            SUPPLIER_PRICES,
            RFQS_MANAGE,
            ORDERS_CREATE,
        ),
    ),
    "warehouse_manager": (
        False,
        "internal",
        {
            **at(
                "branch",
                "organizations.view",
                *DOCUMENT_WRITES,
                INVENTORY_VIEW,
                PROCUREMENT_VIEW,
                PROJECTS_VIEW,
                ASKS_FOR_PURCHASES,
                "inventory.warehouses.manage",
                "inventory.moves.create",
                STOCK_COSTS,
                "inventory.reservations.manage",
                "inventory.counts.manage",
                "inventory.adjustments.approve",
                "inventory.negative_stock.approve",
                RECEIVES,
                INSPECTS,
            ),
            **at(ORG, "inventory.products.manage"),
        },
    ),
    "warehouse_keeper": (
        False,
        "internal",
        at(
            "branch",
            "organizations.view",
            "documents.view",
            "documents.create",
            INVENTORY_VIEW,
            PROCUREMENT_VIEW,
            "inventory.moves.create",
            "inventory.counts.manage",
            RECEIVES,
        ),
    ),
    "maintenance_engineer": (
        False,
        "internal",
        {
            **ADDS_OWN_DOCUMENTS,
            **at("own", CRM_VIEW, INVENTORY_VIEW, PROCUREMENT_VIEW, ASKS_FOR_PURCHASES),
            **at("project", PROJECTS_VIEW),
        },
    ),
    "it_admin": (
        True,
        "internal",
        {
            **at(
                ORG,
                *USERS_ADMIN,
                *ACCESS_READ,
                "access.roles.update",
                "access.assignments.manage",
                "organizations.view",
                "employees.directory.view",
                "audit.security_events.view",
                "audit.login_history.view",
                *SETTINGS_ADMIN,
                "notifications.types.manage",
                "documents.view",
                PROCUREMENT_VIEW,
                ASKS_FOR_PURCHASES,
            ),
            **at("department", SERVICES_VIEW, SERVICES_FULFIL),
        },
    ),
    "employee": (
        False,
        "internal",
        {
            **at(
                ORG,
                "organizations.view",
                "employees.directory.view",
                "approvals.tasks.act",
                "approvals.requests.create",
                "documents.view",
            ),
            **at("project", PROJECTS_VIEW),
        },
    ),
    "auditor": (
        True,
        "internal",
        at(
            ALL,
            "users.view",
            *ACCESS_READ,
            "organizations.view",
            "employees.directory.view",
            "employees.view",
            CONTRACTS_VIEW,
            *RESTRICTED_PROFILE_VIEWS,
            ATTENDANCE_VIEW,
            *LEAVE_VIEWS,
            TIMESHEETS_VIEW,
            SERVICES_VIEW,
            *AUDIT_VIEWS,
            "settings.view",
            "approvals.requests.view",
            "approvals.workflows.view",
            "documents.view",
            CONFIDENTIAL,
            "documents.restricted.view",
            *FINANCE_VIEWS,
            CRM_VIEW,
            INVENTORY_VIEW,
            PROCUREMENT_VIEW,
            SEES_INVOICES,
            SUPPLIER_PRICES,
            STOCK_COSTS,
            *SALES_COSTS,
            TENDERS_VIEW,
            *DEALS_COSTS,
            *PROJECTS_COSTS,
        ),
    ),
    "external_customer": (False, "external_customer", {}),
    "external_supplier": (False, "external_supplier", {}),
}


async def _group_roles(session: AsyncSession) -> dict[str, Role]:
    statement = (
        select(Role)
        .where(Role.organization_id.is_(None))
        .options(selectinload(Role.permissions).selectinload(RolePermission.permission))
    )
    return {role.code: role for role in (await session.execute(statement)).scalars()}


def _grants(role: Role) -> dict[str, str]:
    return {grant.permission.code: grant.data_scope for grant in role.permissions}


async def test_the_templates_grant_the_documented_permissions(db_session: AsyncSession) -> None:
    roles = await _group_roles(db_session)
    assert set(roles) == {*EXPECTED, "super_admin"}
    for code, (requires_mfa, user_type, grants) in EXPECTED.items():
        role = roles[code]
        shared = at(ALL if code in GROUP_WIDE else ORG, *EVERYONE_READS)
        expected = grants | (shared if user_type == "internal" else {})
        assert (role.requires_mfa, role.user_type, _grants(role)) == (
            requires_mfa,
            user_type,
            expected,
        ), code
        assert (role.template_code, role.is_system) == (code, False), code
        assert role.name_en, code
        assert role.name_ar, code


async def test_the_system_role_holds_every_permission_group_wide(db_session: AsyncSession) -> None:
    role = (await _group_roles(db_session))["super_admin"]
    assert (role.is_system, role.requires_mfa, role.template_code) == (True, True, "super_admin")
    assert _grants(role) == at(ALL, *build_registry().permissions)


async def test_templates_grant_only_registered_permissions(db_session: AsyncSession) -> None:
    registered = set(build_registry().permissions)
    for role in (await _group_roles(db_session)).values():
        assert set(_grants(role)) <= registered, role.code
