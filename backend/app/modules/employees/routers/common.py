"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any

from fastapi import Depends

from app.core.database import DbSession
from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, Member, require_membership, require_permission
from app.core.resources import Resources
from app.integrations.object_storage import ObjectStorage
from app.modules.employees import permissions
from app.modules.employees.services.own import OwnRecord, own_record
from app.shared.services.encryption import SecretBox, secret_box_for

TAGS: list[str | Any] = ["employees"]
CONFLICT_RESPONSES = error_responses(409)

CanViewDirectory = Annotated[AccessContext, Depends(require_permission(permissions.DIRECTORY_VIEW))]
CanView = Annotated[AccessContext, Depends(require_permission(permissions.VIEW))]
CanCreate = Annotated[AccessContext, Depends(require_permission(permissions.CREATE))]
CanUpdate = Annotated[AccessContext, Depends(require_permission(permissions.UPDATE))]
CanDelete = Annotated[AccessContext, Depends(require_permission(permissions.DELETE))]
CanViewContracts = Annotated[AccessContext, Depends(require_permission(permissions.CONTRACTS_VIEW))]
CanManageContracts = Annotated[
    AccessContext, Depends(require_permission(permissions.CONTRACTS_MANAGE))
]
CanManageEmploymentTypes = Annotated[
    AccessContext, Depends(require_permission(permissions.EMPLOYMENT_TYPES_MANAGE))
]
CanViewPersonalDetails = Annotated[
    AccessContext, Depends(require_permission(permissions.PERSONAL_DETAILS_VIEW))
]
CanManagePersonalDetails = Annotated[
    AccessContext, Depends(require_permission(permissions.PERSONAL_DETAILS_MANAGE))
]
CanViewNationalId = Annotated[
    AccessContext, Depends(require_permission(permissions.NATIONAL_ID_VIEW))
]
CanViewBankAccounts = Annotated[
    AccessContext, Depends(require_permission(permissions.BANK_ACCOUNTS_VIEW))
]
CanManageBankAccounts = Annotated[
    AccessContext, Depends(require_permission(permissions.BANK_ACCOUNTS_MANAGE))
]
CanManageSkills = Annotated[AccessContext, Depends(require_permission(permissions.SKILLS_MANAGE))]


async def _own(
    session: DbSession,
    member: Annotated[Member, Depends(require_membership(permissions.MODULE_ID))],
) -> OwnRecord:
    return await own_record(session, member)


# The signed-in person's own record, with no permission (PERMISSIONS §6.2).
Own = Annotated[OwnRecord, Depends(_own)]


def _storage(resources: Resources) -> ObjectStorage:
    return resources.storage


# Where the bytes of uploads are, for a file the API reads itself.
Storage = Annotated[ObjectStorage, Depends(_storage)]


def _box(resources: Resources) -> SecretBox:
    return secret_box_for(resources.settings)


# What seals and opens national IDs and account numbers.
Box = Annotated[SecretBox, Depends(_box)]
