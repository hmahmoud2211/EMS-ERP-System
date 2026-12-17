"""`bootstrap-admin`: the deployment's first super admin (SECURITY §3, PERMISSIONS §5; D-075).

- It first syncs the permission catalogue, so the system role is complete.
- With no organization yet it creates the first one; otherwise it uses the one named by
  `EMS_ORGANIZATION_CODE`, or the only one.
- It creates the account, which signs in with the given password and must then turn MFA on, and
  assigns it the system role over that organization.
- Once a super admin exists it changes nothing: run again with the same email, it says so; with
  another, it refuses. Further super admins are made in the app, by a super admin.
"""

from typing import Final

from app.cli.inputs import CliError, Inputs
from app.cli.permissions import describe
from app.cli.runtime import NO_ORGANIZATION, SYSTEM, Runtime
from app.modules.access.services.provisioning import grant_system_role, system_role_holders
from app.modules.access.services.sync import sync_permissions
from app.modules.organizations.interface import OrganizationSummary, active_organizations
from app.modules.organizations.permissions import CREATE as CREATE_ORGANIZATION
from app.modules.organizations.schemas.organizations import OrganizationCreate
from app.modules.organizations.services.organizations import OrganizationService
from app.modules.users.interface import find_user_id_by_email
from app.modules.users.permissions import CREATE as CREATE_USER
from app.modules.users.schemas.users import UserCreate
from app.modules.users.services.accounts import UserAdminService
from app.modules.users.services.passwords import passwords_for

ORGANIZATION_CODE: Final = "EMS_ORGANIZATION_CODE"
# (environment variable, prompt, field) for a new organization. Names are optional one by one.
_REQUIRED: Final = (
    ("EMS_ORGANIZATION_COUNTRY", "Country (ISO 3166-1 alpha-2, e.g. EG)", "country_code"),
    ("EMS_ORGANIZATION_CURRENCY", "Base currency (ISO 4217, e.g. EGP)", "base_currency_code"),
    ("EMS_ORGANIZATION_TIMEZONE", "Time zone (IANA, e.g. Africa/Cairo)", "timezone"),
    ("EMS_ORGANIZATION_LOCALE", "Default language (ar or en)", "default_locale"),
    (
        "EMS_ORGANIZATION_FISCAL_MONTH",
        "First month of the fiscal year (1-12)",
        "fiscal_year_start_month",
    ),
)
_NAMES: Final = (
    ("EMS_ORGANIZATION_NAME_EN", "Legal name in English", "legal_name_en"),
    ("EMS_ORGANIZATION_NAME_AR", "Legal name in Arabic", "legal_name_ar"),
)


async def bootstrap_admin(runtime: Runtime, inputs: Inputs) -> str:
    session = runtime.session
    synced = describe(await sync_permissions(session, runtime.registry.permissions))
    email = inputs.required("EMS_ADMIN_EMAIL", "Super admin email").lower()
    existing = await find_user_id_by_email(session, email)
    holders = await system_role_holders(session)
    if holders:
        if existing in holders:
            return f"{synced}\n{email} is already a super admin. Nothing else changed."
        msg = "A super admin already exists. Further super admins are added in the app."
        raise CliError(msg)
    if existing is not None:
        msg = f"An account with the email {email} already exists. Use another email."
        raise CliError(msg)

    organization = await _organization(runtime, inputs)
    display_name = inputs.required("EMS_ADMIN_NAME", "Super admin display name")
    password = inputs.secret("EMS_ADMIN_PASSWORD", "Super admin password")
    payload = UserCreate(
        email=email, display_name=display_name, password=password, must_change_password=False
    )
    service = UserAdminService(
        session, SYSTEM.access(organization.id, CREATE_USER), runtime.memberships
    )
    user = await service.create(payload, passwords_for(runtime.settings))
    await grant_system_role(session, user.id, organization.id)
    return (
        f"{synced}\nCreated the super admin {email} in organization {organization.code}. "
        "Sign in with it and turn on MFA: until then every permission is refused."
    )


async def _organization(runtime: Runtime, inputs: Inputs) -> OrganizationSummary:
    organizations = await active_organizations(runtime.session, None)
    code = inputs.environ.get(ORGANIZATION_CODE, "").strip().upper()
    if organizations:
        chosen = [o for o in organizations if o.code == code] if code else organizations
        if len(chosen) == 1:
            return chosen[0]
        msg = (
            f"No active organization has the code {code}."
            if code
            else f"There are several organizations: set {ORGANIZATION_CODE} to choose one."
        )
        raise CliError(msg)
    values: dict[str, str | None] = {"code": code or inputs.required(ORGANIZATION_CODE, "Code")}
    for name, label, field in _NAMES:
        values[field] = inputs.optional(name, label)
    for name, label, field in _REQUIRED:
        values[field] = inputs.required(name, label)
    payload = OrganizationCreate.model_validate(values)
    access = SYSTEM.access(NO_ORGANIZATION, CREATE_ORGANIZATION)
    service = OrganizationService(runtime.session, access)
    created = await service.create(payload, runtime.registry.organization_setups)
    return OrganizationSummary.model_validate(created)
