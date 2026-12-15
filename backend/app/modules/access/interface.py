"""Public interface of `access`, the only part other modules may import (ARCHITECTURE §6.2).

- `effective_access`: every permission a user holds in an organization, with its data scope, and
  whether MFA must be turned on first. For the bootstrap (`settings`).
- `acting_organization_ids`: the organizations a user can act in.

Permission checks themselves go through the kernel (`require_permission`), never through here.
"""

from app.modules.access.services.effective import (
    EffectiveAccess,
    acting_organization_ids,
    effective_access,
)

__all__ = ["EffectiveAccess", "acting_organization_ids", "effective_access"]
