"""Business and platform modules, one package per module id in MODULE_REGISTRY §4.

INSTALLED_MODULES lists the packages the app loads, in dependency order (ARCHITECTURE §7).
Later Phase 1 items add the rest of layer L1.
"""

INSTALLED_MODULES: tuple[str, ...] = (
    "users",
    "organizations",
    "access",
    "employees",
    "auth",
    "audit",
    "settings",
)
