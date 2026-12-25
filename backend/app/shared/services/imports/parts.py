"""From a row's cells to the request a service takes (D-112)."""

import uuid
from collections.abc import Mapping
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ValidationError

from app.core.error_handlers import schema_details
from app.shared.services.imports.cells import CellError, Column, by_field
from app.shared.services.imports.problems import Issues
from app.shared.services.imports.sheet import Row

# model -> code or name, as the column reads it -> id.
type References = dict[type[Any], dict[str, uuid.UUID]]


def read_part[SchemaT: BaseModel, ColumnT: StrEnum](
    schema: type[SchemaT],
    row: Row[ColumnT],
    columns: Mapping[ColumnT, Column],
    references: References,
    issues: Issues,
) -> SchemaT | None:
    """The request these columns fill, or None with the row's issues."""
    values, unread = {}, set()
    for name, column in columns.items():
        cell = row.cells.get(name)
        if cell is None:
            continue
        try:
            values[column.field] = _value(cell, column, references)
        except CellError as error:
            issues.add(error.problem, name)
            unread.add(column.field)
    try:
        part = schema.model_validate(values)
    except ValidationError as error:
        details = [each for each in schema_details(error) if each.field not in unread]
        issues.add_details(details, by_field(columns))
        return None
    return None if unread else part


def _value(cell: str, column: Column, references: References) -> object:
    value = column.read(cell)
    if column.names is None:
        return value
    known = references.get(column.names, {})
    wanted = value if isinstance(value, list) else [value]
    ids = [known[name] for name in wanted if name in known]
    if len(ids) < len(wanted):
        raise CellError(column.unknown)
    return ids if isinstance(value, list) else ids[0]
