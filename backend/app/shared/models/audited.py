"""How a model is audited (SECURITY §13, D-073): the policy it declares as `__audit__`.

Every insert, update, and delete of a model with a policy becomes an audit event in the same
transaction, as `<entity_type>.created`, `.updated`, or `.deleted`. Models without one, such as
sessions and one-time tokens, are recorded elsewhere (the login history) or not at all.
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Final

from sqlalchemy.orm import Session

# Bookkeeping that every event already carries (actor, time), that only counts edits, or that
# PostgreSQL derives from columns recorded themselves (`search_text`).
NOT_RECORDED: Final = frozenset(
    {"id", "created_at", "updated_at", "created_by_id", "updated_by_id", "version", "search_text"}
)
REDACTED: Final = "[REDACTED]"

# Finds the organization of a record that doesn't carry one, from the record it belongs to.
type OrganizationOf = Callable[[Session, Any], uuid.UUID | None]


@dataclass(frozen=True)
class AuditPolicy:
    # `<module>.<entity>`, e.g. `organizations.branch`.
    entity_type: str
    # Recorded as "[REDACTED]": that they changed shows, never their values.
    redacted: frozenset[str] = field(default_factory=frozenset)
    # Operational columns, such as sign-in counters: left out, and a change to them alone is not
    # an event. What matters in them is recorded as a security event instead.
    ignored: frozenset[str] = field(default_factory=frozenset)
    # The attribute naming the record's organization, a function that finds it, or None for
    # deployment-level records. A record without an organization is in the deployment chain.
    organization: str | OrganizationOf | None = "organization_id"
    # The attribute that identifies the record in the trail.
    entity_id: str = "id"

    def is_redacted(self, name: str) -> bool:
        return name in self.redacted or name.endswith("_hash") or "secret" in name

    def is_recorded(self, name: str) -> bool:
        return name not in NOT_RECORDED and name not in self.ignored
