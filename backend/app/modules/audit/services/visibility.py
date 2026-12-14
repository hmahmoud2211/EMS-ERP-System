"""Which audit records a caller sees (SECURITY §13, §14, D-073).

- `all`: every record of every organization, and the deployment-level ones.
- Organization-wide: the active organization's records, and the deployment-level records about
  its members' accounts.
- Narrower: the same, limited to the accounts in reach: who acted, for the trail, and whose
  account it concerns, for security events and the login history.
"""

from typing import Any

from sqlalchemy import ColumnElement, and_, or_, true

from app.modules.auth.interface import LoginEvent
from app.shared.models.audit import ACCOUNT_ENTITY, AuditEvent, SecurityEvent
from app.shared.services.membership import Memberships
from app.shared.services.scope import OrgScope


def _accounts(scope: OrgScope, memberships: Memberships, column: Any) -> ColumnElement[bool]:
    condition = memberships.visible(scope, column)
    return true() if condition is None else condition


def trail_filter(scope: OrgScope, memberships: Memberships) -> ColumnElement[bool] | None:
    if scope.spans_all_organizations:
        return None
    own = AuditEvent.organization_id == scope.organization_id
    if scope.narrow_reach is not None:
        own = and_(own, _accounts(scope, memberships, AuditEvent.actor_user_id))
    about_members = and_(
        AuditEvent.organization_id.is_(None),
        AuditEvent.entity_type == ACCOUNT_ENTITY,
        _accounts(scope, memberships, AuditEvent.entity_id),
    )
    return or_(own, about_members)


def security_filter(scope: OrgScope, memberships: Memberships) -> ColumnElement[bool] | None:
    if scope.spans_all_organizations:
        return None
    own = SecurityEvent.organization_id == scope.organization_id
    if scope.narrow_reach is not None:
        own = and_(own, _accounts(scope, memberships, SecurityEvent.user_id))
    about_members = and_(
        SecurityEvent.organization_id.is_(None),
        _accounts(scope, memberships, SecurityEvent.user_id),
    )
    return or_(own, about_members)


def login_filter(scope: OrgScope, memberships: Memberships) -> ColumnElement[bool] | None:
    """Sign-ins of the accounts in view. Attempts that matched no account need `all`."""
    return memberships.visible(scope, LoginEvent.user_id)
