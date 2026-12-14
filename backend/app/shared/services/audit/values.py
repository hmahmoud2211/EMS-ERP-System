"""Turning records into the `changes` of an audit event (SECURITY §13).

Values become plain JSON (strings, integers, booleans, null, lists, objects), so an event hashes
the same when it is written and when it is read back for verification. Money and other decimals
stay exact as strings.
"""

import datetime as dt
from enum import Enum
from typing import Any

from sqlalchemy import inspect

from app.shared.models.audited import REDACTED, AuditPolicy

type Changes = dict[str, dict[str, Any]]


def jsonable(value: Any) -> Any:
    """`value` as plain JSON data."""
    if isinstance(value, Enum):
        value = value.value
    if value is None or isinstance(value, bool | int | str):
        return value
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, list | tuple | set | frozenset):
        return [jsonable(item) for item in value]
    return _text(value)


def _text(value: Any) -> str:
    if isinstance(value, dt.datetime):
        return value.astimezone(dt.UTC).isoformat()
    if isinstance(value, dt.date | dt.time):
        return value.isoformat()
    if isinstance(value, bytes):
        return "[BINARY]"
    # UUIDs, decimals, floats, and network addresses: their exact text.
    return str(value)


def _shown(policy: AuditPolicy, name: str, value: Any) -> Any:
    if value is not None and policy.is_redacted(name):
        return REDACTED
    return jsonable(value)


def snapshot(instance: object, policy: AuditPolicy) -> dict[str, Any]:
    """The loaded column values of a record. Defaults the database fills in later are left out."""
    state = inspect(instance)
    values: dict[str, Any] = {}
    for attribute in state.mapper.column_attrs:
        name = attribute.key
        if policy.is_recorded(name) and name in state.dict:
            values[name] = _shown(policy, name, state.dict[name])
    return values


def changes_of(instance: object, verb: str, policy: AuditPolicy) -> Changes | None:
    """`{"after": ...}` for a new record, `{"before": ...}` for a deleted one, and the changed
    columns only, before and after, for an update. None when nothing recorded changed."""
    if verb == "created":
        return {"after": snapshot(instance, policy)}
    if verb == "deleted":
        return {"before": snapshot(instance, policy)}
    state = inspect(instance)
    before: dict[str, Any] = {}
    after: dict[str, Any] = {}
    for attribute in state.mapper.column_attrs:
        name = attribute.key
        history = state.attrs[name].history
        if not history.added or not policy.is_recorded(name):
            continue
        # SQLAlchemy reports a value set to what it was as unchanged, so `added` is a real change.
        if history.deleted:
            before[name] = _shown(policy, name, history.deleted[0])
        after[name] = _shown(policy, name, history.added[0])
    if not after:
        return None
    return {"before": before, "after": after}
