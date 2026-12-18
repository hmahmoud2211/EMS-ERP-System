"""Every permission-checked endpoint of the module, with a valid request (D-057).

The paths name a flag key, a module id, or a document type rather than a record, so the table holds
concrete URLs next to the declared route. The document type is a synthetic one (`numbering.py`).
`GET /me/bootstrap` and the reference lists need only a signed-in user; their own tests cover them.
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
    # The answer once the permission lets the request through.
    passes: int = 200

    @property
    def name(self) -> str:
        return f"{self.method} {self.route}"


FLAG = "/api/v1/feature-flags/{id}"
MODULE = "/api/v1/module-settings/{id}"
SEQUENCE = "/api/v1/document-sequences/{id}"
REQUEST_SEQUENCE = "/api/v1/document-sequences/settings.test_request"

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
    SettingsEndpoint(
        "PUT",
        "/api/v1/branding/logo",
        "/api/v1/branding/logo",
        permissions.BRANDING_MANAGE,
        {"file_id": "00000000-0000-7000-8000-000000000001"},
        # Past the permission, the file is refused: it isn't the caller's upload.
        # `test_branding_api.py` gives the organization a logo.
        passes=422,
    ),
    SettingsEndpoint(
        "DELETE",
        "/api/v1/branding/logo",
        "/api/v1/branding/logo",
        permissions.BRANDING_MANAGE,
        passes=204,
    ),
    SettingsEndpoint(
        "GET", "/api/v1/document-sequences", "/api/v1/document-sequences", permissions.VIEW
    ),
    SettingsEndpoint("GET", SEQUENCE, REQUEST_SEQUENCE, permissions.VIEW),
    SettingsEndpoint(
        "PUT",
        SEQUENCE,
        REQUEST_SEQUENCE,
        permissions.SEQUENCES_MANAGE,
        {"prefix": "REQ-{YYYY}-", "padding": 5, "reset_policy": "yearly"},
    ),
    SettingsEndpoint(
        "POST",
        f"{SEQUENCE}/actions/set-next-number",
        f"{REQUEST_SEQUENCE}/actions/set-next-number",
        permissions.SEQUENCES_MANAGE,
        {"next_number": 5},
    ),
    *(
        SettingsEndpoint(
            "POST",
            f"/api/v1/currencies/{{id}}/actions/{action}",
            f"/api/v1/currencies/{code}/actions/{action}",
            permissions.CURRENCIES_MANAGE,
            needs=DataScope.ALL,
        )
        for action, code in (("activate", "AED"), ("deactivate", "OMR"))
    ),
]
