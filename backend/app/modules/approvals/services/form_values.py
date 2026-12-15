"""Checks a generic request's values against its form version (Rule §14, D-090).

The app runs the same checks to guide the requester; these are the ones that count.

- Fields are read in the form's order. A field whose `visible_when` isn't true is hidden, and its
  value is dropped, never stored. `required_when` adds to `required` when it is true. Conditions
  test earlier fields' values with three-valued logic: unknown neither shows nor requires a field.
- A draft may leave fields empty; a submission may not leave out a required one. A required
  checkbox or switch must be on.
- Each value takes its type's form (`field_values.py`), and an employee or department must be
  active in the organization. `request_files.py` then takes the files.
"""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.modules.approvals.enums import FieldType
from app.modules.approvals.schemas.conditions import Condition, stored
from app.modules.approvals.schemas.forms import CurrencyField, FileField, FormField, FormSchema
from app.modules.approvals.services.conditions import evaluate
from app.modules.approvals.services.field_values import (
    BOOLEAN_TYPES,
    Invalid,
    is_empty,
    parse,
)
from app.modules.approvals.services.form_checks import fact_of
from app.modules.employees.interface import active_employee_ids
from app.modules.organizations.interface import Department, RecordStatus
from app.shared.models.reference import Currency
from app.shared.services.approvables import FactKind


@dataclass(frozen=True)
class CleanValues:
    values: dict[str, Any]
    # What each of the form's file fields holds, also when that is nothing.
    files: dict[str, list[uuid.UUID]]
    # The form's amount field, if it has one and it is filled in.
    amount: Decimal | None = None
    currency_code: str | None = None


class FormValues:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    async def clean(
        self, schema: FormSchema, raw: Mapping[str, Any], *, complete: bool
    ) -> CleanValues:
        """The values to store; `422 validation_error` with every problem, at `values.<key>`."""
        fields = schema.all_fields()
        details = [
            field_detail(f"values.{key}", FieldErrorCode.UNKNOWN_FIELD)
            for key in raw
            if key not in {field.key for field in fields}
        ]
        minor_units = await self._minor_units(fields)
        values: dict[str, Any] = {}
        kinds: dict[str, FactKind] = {}
        for field in fields:
            if field.visible_when is not None and not self._holds(
                field.visible_when, values, kinds
            ):
                continue
            value = raw.get(field.key)
            if is_empty(value) or (value is False and field.type in BOOLEAN_TYPES):
                if complete and self._required(field, values, kinds):
                    details.append(field_detail(f"values.{field.key}", FieldErrorCode.REQUIRED))
                if value is False:  # Off is a known value, which later conditions can test.
                    values[field.key] = False
                    kinds[field.key] = FactKind.BOOLEAN
                continue
            try:
                values[field.key] = parse(field, value, minor_units)
            except Invalid as problem:
                path = ".".join(filter(None, ("values", field.key, problem.part)))
                details.append(field_detail(path, problem.code, problem.params))
                continue
            if (fact := fact_of(field)) is not None:
                kinds[field.key] = fact.kind
        details += await self._references(fields, values)
        if details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
        return self._result(fields, values)

    def _holds(
        self, condition: Condition, values: dict[str, Any], kinds: dict[str, FactKind]
    ) -> bool:
        facts = {key: values[key] for key in kinds}
        return evaluate(stored(condition), facts, kinds) is True

    def _required(
        self, field: FormField, values: dict[str, Any], kinds: dict[str, FactKind]
    ) -> bool:
        return field.required or (
            field.required_when is not None and self._holds(field.required_when, values, kinds)
        )

    async def _minor_units(self, fields: list[FormField]) -> dict[str, int]:
        codes = {code for f in fields if isinstance(f, CurrencyField) for code in f.currencies}
        if not codes:
            return {}
        statement = select(Currency.code, Currency.minor_units).where(
            Currency.code.in_(codes), Currency.is_active
        )
        return {row.code: row.minor_units for row in await self.session.execute(statement)}

    async def _references(
        self, fields: list[FormField], values: dict[str, Any]
    ) -> list[ErrorDetail]:
        chosen = {
            kind: {
                f.key: uuid.UUID(values[f.key])
                for f in fields
                if f.type is kind and f.key in values
            }
            for kind in (FieldType.EMPLOYEE, FieldType.DEPARTMENT)
        }
        employees = chosen[FieldType.EMPLOYEE]
        found = await active_employee_ids(self.session, self.organization_id, employees.values())
        departments = chosen[FieldType.DEPARTMENT]
        if departments:
            statement = select(Department.id).where(
                Department.organization_id == self.organization_id,
                Department.id.in_(departments.values()),
                Department.status == RecordStatus.ACTIVE,
            )
            found |= set((await self.session.execute(statement)).scalars())
        return [
            field_detail(f"values.{key}", FieldErrorCode.INVALID_REFERENCE)
            for key, record_id in (employees | departments).items()
            if record_id not in found
        ]

    def _result(self, fields: list[FormField], values: dict[str, Any]) -> CleanValues:
        files = {
            field.key: [uuid.UUID(file_id) for file_id in values.get(field.key, [])]
            for field in fields
            if isinstance(field, FileField)
        }
        for field in fields:
            if isinstance(field, CurrencyField) and field.is_amount and field.key in values:
                money = values[field.key]
                return CleanValues(values, files, Decimal(money["amount"]), money["currency"])
        return CleanValues(values, files)
