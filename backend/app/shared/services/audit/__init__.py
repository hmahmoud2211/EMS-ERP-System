"""The audit log (SECURITY §13, D-073): every change to an audited record, chained per organization.

A model opts in with `__audit__ = AuditPolicy(...)`. Its inserts, updates, and deletes are recorded
when the session commits, with the actor, request, and the changed columns (secrets redacted).
Services add security events with `record_security_event` and other actions with `record_event`.
"""

from sqlalchemy import event
from sqlalchemy.orm import Session

from app.shared.services.audit.events import capture_changes, record_event, record_security_event
from app.shared.services.audit.writer import drop_rolled_back, forget, log_written, write_pending

__all__ = ["install", "record_event", "record_security_event"]

_LISTENERS = (
    ("after_flush", capture_changes),
    ("before_commit", write_pending),
    ("after_commit", log_written),
    ("after_soft_rollback", drop_rolled_back),
    ("after_transaction_end", forget),
)


def install() -> None:
    """Listens to every ORM session. Safe to call more than once."""
    for name, listener in _LISTENERS:
        if not event.contains(Session, name, listener):
            event.listen(Session, name, listener)
