"""Every permission-checked endpoint of the module, with a valid request (D-057).

The paths name a flag key or a module id rather than a record, so the table holds concrete URLs
next to the declared route. `GET /me/bootstrap` needs only a signed-in user; its own tests cover
it.
"""

from dataclasses import dataclass
from typing import Any, Final

from app.modules.settings import permissions
from app.shared.services.scope import DataScope

DEFAULT_POLICY_BODY: Final = {
    "min_length": 14,
    "require_upper": False,
    "require_lower": False,
    "require_digit": True,
    "require_symbol": False,
    "max_age_days": None,
    "history_count": 6,
    "lockout_threshold": 8,
    "lockout_minutes": 30,
    "mfa_required": False,
}


@dataclass(frozen=True)
class SettingsEndpoint:
    method: str
    route: str  # As `declared_routes` names it.
    url: str
    permission: str
    body: dict[str, Any] | None = None
    # The scope the endpoint needs, when it is wider than the organization.
    needs: DataScope = DataScope.ORGANIZATION

    @property
    def name(self) -> str:
        return f"{self.method} {self.route}"


FLAG = "/api/v1/feature-flags/{id}"
MODULE = "/api/v1/module-settings/{id}"

ENDPOINTS: list[SettingsEndpoint] = [
    SettingsEndpoint("GET", "/api/v1/feature-flags", "/api/v1/feature-flags", permissions.VIEW),
    SettingsEndpoint(
        "PUT",
        FLAG,
        "/api/v1/feature-flags/module.employees",
        permissions.FEATURE_FLAGS_MANAGE,
        {"enabled": True},
    ),
    SettingsEndpoint(
        "PUT",
        f"{FLAG}/deployment-default",
        "/api/v1/feature-flags/module.employees/deployment-default",
        permissions.FEATURE_FLAGS_MANAGE,
        {"enabled": None},
        DataScope.ALL,
    ),
    SettingsEndpoint("GET", "/api/v1/module-settings", "/api/v1/module-settings", permissions.VIEW),
    SettingsEndpoint(
        "PUT",
        MODULE,
        "/api/v1/module-settings/employees",
        permissions.MODULES_MANAGE,
        {"enabled": True},
    ),
    SettingsEndpoint("GET", "/api/v1/password-policy", "/api/v1/password-policy", permissions.VIEW),
    SettingsEndpoint(
        "PUT",
        "/api/v1/password-policy",
        "/api/v1/password-policy",
        permissions.PASSWORD_POLICY_MANAGE,
        DEFAULT_POLICY_BODY,
    ),
    SettingsEndpoint("GET", "/api/v1/branding", "/api/v1/branding", permissions.VIEW),
    SettingsEndpoint(
        "PUT",
        "/api/v1/branding",
        "/api/v1/branding",
        permissions.BRANDING_MANAGE,
        {"primary_color": "#0b5fff", "secondary_color": None},
    ),
]
