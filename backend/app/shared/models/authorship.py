"""Who created and last changed a record (DATABASE_SCHEMA §1, D-066).

Models add `AuthoredMixin`. A `before_flush` listener fills both columns from the signed-in user of
the request (`user_id_var`, set by authentication), so services never pass the user around.
Changes made outside a request, such as migrations, command-line tools, and sign-in bookkeeping
written with Core statements, leave them unchanged.

The columns reference `users`, the platform module every deployment installs.
"""

import uuid
from typing import Any

from sqlalchemy import ForeignKey, event
from sqlalchemy.orm import Mapped, Session, UOWTransaction, declared_attr, mapped_column

from app.core.request_context import user_id_var


class AuthoredMixin:
    @declared_attr
    def created_by_id(cls) -> Mapped[uuid.UUID | None]:  # noqa: N805  # SQLAlchemy passes the class.
        return mapped_column(ForeignKey("users.id"), sort_order=95)

    @declared_attr
    def updated_by_id(cls) -> Mapped[uuid.UUID | None]:  # noqa: N805
        return mapped_column(ForeignKey("users.id"), sort_order=95)


@event.listens_for(Session, "before_flush")
def _stamp_authors(session: Session, _: UOWTransaction, __: Any) -> None:
    raw = user_id_var.get()
    if raw is None:
        return
    user_id = uuid.UUID(raw)
    for instance in session.new:
        if isinstance(instance, AuthoredMixin):
            instance.created_by_id = user_id
            instance.updated_by_id = user_id
    for instance in session.dirty:
        if isinstance(instance, AuthoredMixin) and session.is_modified(instance):
            instance.updated_by_id = user_id
