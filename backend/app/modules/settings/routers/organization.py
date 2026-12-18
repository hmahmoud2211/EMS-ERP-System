"""The organization's security policy and branding: `/password-policy`, `/branding` (D-074).

The logo is uploaded through `/files` for `settings.logo`, then given to the branding (D-127).
"""

from fastapi import APIRouter, status

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.modules.settings.routers.common import (
    STEP_UP,
    TAGS,
    CanManageBranding,
    CanManagePasswordPolicy,
    CanView,
)
from app.modules.settings.schemas.branding import BrandingRead, BrandingUpdate, LogoUpdate
from app.modules.settings.schemas.policy import PasswordPolicyRead, PasswordPolicyUpdate
from app.modules.settings.services.branding import BrandingService
from app.modules.settings.services.password_policy import PasswordPolicyService

router = APIRouter(tags=TAGS)


@router.get("/password-policy", name="settings_get_password_policy")
async def get_password_policy(session: DbSession, access: CanView) -> PasswordPolicyRead:
    """The organization's policy, or the defaults (`customized: false`)."""
    return await PasswordPolicyService(session, access).get()


@router.put("/password-policy", name="settings_update_password_policy", dependencies=STEP_UP)
async def replace_password_policy(
    payload: PasswordPolicyUpdate, session: DbSession, access: CanManagePasswordPolicy
) -> PasswordPolicyRead:
    """Replaces the policy. Needs step-up. Members of several organizations follow the strictest
    one; MFA applies to everyone acting in this organization."""
    return await PasswordPolicyService(session, access).replace(payload)


@router.get("/branding", name="settings_get_branding")
async def get_branding(session: DbSession, access: CanView) -> BrandingRead:
    return await BrandingService(session, access).get()


@router.put("/branding", name="settings_update_branding")
async def replace_branding(
    payload: BrandingUpdate, session: DbSession, access: CanManageBranding
) -> BrandingRead:
    """`#RRGGBB` colours; the app falls back to its own where contrast is too low."""
    return await BrandingService(session, access).replace(payload)


@router.put("/branding/logo", name="settings_set_logo", responses=error_responses(422))
async def set_logo(
    payload: LogoUpdate, session: DbSession, access: CanManageBranding
) -> BrandingRead:
    """The caller's own upload for `settings.logo`: a JPEG, PNG, or WebP image. It replaces the
    logo before it, which is deleted. `422 file_id` for any other file."""
    return await BrandingService(session, access).set_logo(payload.file_id)


@router.delete(
    "/branding/logo", name="settings_remove_logo", status_code=status.HTTP_204_NO_CONTENT
)
async def remove_logo(session: DbSession, access: CanManageBranding) -> None:
    """Documents show the organization's name without a logo from then on."""
    await BrandingService(session, access).set_logo(None)
