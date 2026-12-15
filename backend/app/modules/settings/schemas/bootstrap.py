"""`GET /me/bootstrap`: what the app needs at start-up (MODULE_REGISTRY §1, D-074).

The shape is a contract with the app (`contracts/bootstrap.schema.json`): fields may be added, never
removed or changed (API_CONVENTIONS §1).
"""

import uuid

from pydantic import Field

from app.modules.organizations.interface import OrganizationSummary
from app.modules.settings.schemas.branding import BrandingRead
from app.modules.users.interface import MeRead
from app.shared.schemas.base import ResponseSchema
from app.shared.services.scope import DataScope


class BootstrapRead(ResponseSchema):
    user: MeRead
    organizations: list[OrganizationSummary] = Field(
        description="The organizations the user can act in, by code"
    )
    active_organization_id: uuid.UUID | None = Field(
        description="`X-Organization-ID` if sent, else the first organization; null if none"
    )
    permissions: dict[str, DataScope] = Field(
        description="Each permission held in the active organization, with its data scope"
    )
    password_change_required: bool = Field(
        description="Nothing is permitted until the user changes their password (D-063)"
    )
    mfa_enrollment_required: bool = Field(
        description="Nothing is permitted until the user turns MFA on (SECURITY §3.7)"
    )
    modules: list[str] = Field(description="The modules available in the active organization")
    feature_flags: dict[str, bool] = Field(description="Every flag, as it applies")
    branding: BrandingRead
