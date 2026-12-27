"""Business and platform modules, one package per module id in MODULE_REGISTRY §4.

INSTALLED_MODULES lists the packages the app loads, in dependency order (ARCHITECTURE §7):
layer L1, the shared services of layer L2, then the business modules as they are built.
"""

INSTALLED_MODULES: tuple[str, ...] = (
    "users",
    "organizations",
    "access",
    "employees",
    "auth",
    "audit",
    "settings",
    "approvals",
    "notifications",
    "documents",
    "calendar",
    "search",
    "finance",
    "attendance",
    "leave",
    "timesheets",
    "employee_services",
    "communication",
    "inventory",
    "procurement",
    "crm",
    "sales",
    "tenders",
    "contracts",
    "projects",
)
