"""Public interface of `access`, the only part other modules may import (ARCHITECTURE §6.2).

- `effective_access`: every permission a user holds in an organization, with its data scope, and
  whether MFA must be turned on first. For the bootstrap (`settings`).
- `acting_organization_ids`: the organizations a user can act in.
- `role_holders` and `role_exists`: who holds a role where, for approval routing (D-089).
- `staff_roles`: the roles people of an organization can hold, to choose one for an approval step.
  `RoleSummary` is how a response names one (D-096).
- `permission_holders`: who holds a permission over the whole organization, to notify them (D-091);
  `permission_holders_among`: who of some accounts holds it at all (D-111).

Permission checks themselves go through the kernel (`require_permission`), never through here.
"""

from app.modules.access.enums import AssignmentScope
from app.modules.access.repositories.holders import (
    RoleHolder,
    permission_holders,
    permission_holders_among,
    role_exists,
    role_holders,
    staff_roles,
)
from app.modules.access.schemas.roles import RoleSummary
from app.modules.access.services.effective import (
    EffectiveAccess,
    acting_organization_ids,
    effective_access,
)

__all__ = [
    "AssignmentScope",
    "EffectiveAccess",
    "RoleHolder",
    "RoleSummary",
    "acting_organization_ids",
    "effective_access",
    "permission_holders",
    "permission_holders_among",
    "role_exists",
    "role_holders",
    "staff_roles",
]
