"""Checks a form version's schema before it is saved (D-090). Every problem is reported at once.

- keys are unique: fields across the form, sections within it. `amount` and `currency_code` are
  the built-in facts' names, so no field may take them;
- every field and option has a label, and a field's options have distinct values;
- bounds are in order, currencies are active, and one field at most is the request's amount;
- `visible_when` and `required_when` test only earlier fields, as conditions fit them.
"""

from typing import Any, Final

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, ErrorDetail, FieldErrorCode
from app.modules.approvals.enums import FieldType
from app.modules.approvals.schemas.conditions import Condition
from app.modules.approvals.schemas.forms import (
    CurrencyField,
    FormField,
    FormSchema,
    MultiSelectField,
    NumberField,
    RadioField,
    SelectField,
)
from app.modules.approvals.services.conditions import problems
from app.shared.models.reference import Currency
from app.shared.services.approvables import AMOUNT, CURRENCY, Fact, FactKind

RESERVED_KEYS: Final = frozenset({AMOUNT, CURRENCY})
# The field types a condition may test, as facts; the others can't be compared.
FACT_KINDS: Final = {
    FieldType.TEXT: FactKind.STRING,
    FieldType.EMAIL: FactKind.STRING,
    FieldType.PHONE: FactKind.STRING,
    FieldType.NUMBER: FactKind.DECIMAL,
    FieldType.SELECT: FactKind.CHOICE,
    FieldType.RADIO: FactKind.CHOICE,
    FieldType.CHECKBOX: FactKind.BOOLEAN,
    FieldType.SWITCH: FactKind.BOOLEAN,
    FieldType.EMPLOYEE: FactKind.UUID,
    FieldType.DEPARTMENT: FactKind.UUID,
}


def fact_of(field: FormField) -> Fact | None:
    """The fact a condition tests the field's value as, or None if it can't be tested."""
    kind = FACT_KINDS.get(field.type)
    if kind is None:
        return None
    choices: tuple[str, ...] = ()
    if isinstance(field, SelectField | RadioField):
        choices = tuple(option.value for option in field.options)
    return Fact(field.key, kind, choices)


class FormChecker:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.details: list[ErrorDetail] = []

    def _problem(
        self, field: str, code: FieldErrorCode, key: str | None = None, **params: Any
    ) -> None:
        message_key = f"errors.approvals.{key}" if key else None
        self.details.append(field_detail(field, code, params, message_key=message_key))

    async def check(self, schema: FormSchema) -> None:
        """`422 validation_error` with every problem, if there is one."""
        earlier: dict[str, Fact] = {}
        seen_keys: set[str] = set()
        section_keys: set[str] = set()
        amounts = 0
        for s_index, section in enumerate(schema.sections):
            if section.key in section_keys:
                self._problem(f"sections.{s_index}.key", FieldErrorCode.NOT_UNIQUE)
            section_keys.add(section.key)
            for f_index, field in enumerate(section.fields):
                prefix = f"sections.{s_index}.fields.{f_index}"
                if field.key in seen_keys:
                    self._problem(f"{prefix}.key", FieldErrorCode.NOT_UNIQUE)
                elif field.key in RESERVED_KEYS:
                    self._problem(
                        f"{prefix}.key", FieldErrorCode.INVALID_CHOICE, "form_key_reserved"
                    )
                seen_keys.add(field.key)
                self._check_field(prefix, field)
                self._check_conditions(prefix, field, earlier)
                if isinstance(field, CurrencyField) and field.is_amount:
                    amounts += 1
                    if amounts > 1:
                        self._problem(
                            f"{prefix}.is_amount", FieldErrorCode.NOT_UNIQUE, "form_amount"
                        )
                if (fact := fact_of(field)) is not None:
                    earlier[field.key] = fact
        await self._check_currencies(schema)
        if self.details:
            raise AppError(ErrorCode.VALIDATION_ERROR, details=self.details)

    def _check_field(self, prefix: str, field: FormField) -> None:
        if field.label_en is None and field.label_ar is None:
            for name in ("label_en", "label_ar"):
                self._problem(f"{prefix}.{name}", FieldErrorCode.REQUIRED)
        if (
            isinstance(field, NumberField | CurrencyField)
            and field.min is not None
            and field.max is not None
            and field.min > field.max
        ):
            self._problem(f"{prefix}.max", FieldErrorCode.OUT_OF_RANGE, "form_bounds")
        if isinstance(field, SelectField | MultiSelectField | RadioField):
            values: set[str] = set()
            for o_index, option in enumerate(field.options):
                path = f"{prefix}.options.{o_index}"
                if option.value in values:
                    self._problem(f"{path}.value", FieldErrorCode.NOT_UNIQUE)
                values.add(option.value)
                if option.label_en is None and option.label_ar is None:
                    self._problem(f"{path}.label_en", FieldErrorCode.REQUIRED)
            if isinstance(field, MultiSelectField) and (field.max_items or 0) > len(field.options):
                self._problem(f"{prefix}.max_items", FieldErrorCode.OUT_OF_RANGE)

    def _check_conditions(self, prefix: str, field: FormField, earlier: dict[str, Fact]) -> None:
        conditions: dict[str, Condition | None] = {
            "visible_when": field.visible_when,
            "required_when": field.required_when,
        }
        for name, condition in conditions.items():
            if condition is None:
                continue
            for problem in problems(condition, earlier):
                path = f"{prefix}.{name}.{problem.path}".rstrip(".")
                self.details.append(
                    field_detail(
                        path, problem.code, problem.params, message_key=problem.message_key
                    )
                )

    async def _check_currencies(self, schema: FormSchema) -> None:
        wanted = {
            (s_index, f_index): field.currencies
            for s_index, section in enumerate(schema.sections)
            for f_index, field in enumerate(section.fields)
            if isinstance(field, CurrencyField)
        }
        codes = {code for currencies in wanted.values() for code in currencies}
        if not codes:
            return
        statement = select(Currency.code).where(Currency.code.in_(codes), Currency.is_active)
        active = set((await self.session.execute(statement)).scalars())
        for (s_index, f_index), currencies in wanted.items():
            for c_index, code in enumerate(currencies):
                if code not in active:
                    path = f"sections.{s_index}.fields.{f_index}.currencies.{c_index}"
                    self._problem(path, FieldErrorCode.INVALID_CHOICE, "form_currency")
