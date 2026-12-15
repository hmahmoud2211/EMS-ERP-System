"""The dynamic-form language (Rule §14, D-090): data the app renders, never code.

A form is sections of fields. Every field has a key, AR/EN labels, and an allowlisted `type`, with
the settings that type takes:

    {"sections": [{"key": "trip", "title_en": "Trip", "fields": [
        {"key": "destination", "type": "text", "label_en": "Destination", "required": true},
        {"key": "trip_type", "type": "radio", "label_en": "Trip type", "options": [
            {"value": "domestic", "label_en": "Domestic"},
            {"value": "abroad", "label_en": "Abroad"}]},
        {"key": "visa_needed", "type": "switch", "label_en": "Visa needed",
         "visible_when": {"field": "trip_type", "op": "eq", "value": "abroad"}}]}]}

`visible_when` and `required_when` use the step-condition language (`conditions.py`) over the
values of earlier fields. Whether a form fits together is checked by `services/form_checks.py`.
"""

from decimal import Decimal
from typing import Annotated, Any, Final, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer

from app.modules.approvals.enums import FieldType
from app.modules.approvals.schemas.conditions import Condition, stored
from app.shared.services.approvables import FACT_NAME_PATTERN

MAX_SECTIONS: Final = 10
MAX_FIELDS: Final = 50
MAX_OPTIONS: Final = 50
MAX_RADIO_OPTIONS: Final = 10
MAX_CURRENCIES: Final = 10
MAX_FILES: Final = 10
TEXT_LENGTH_RANGE: Final = (1, 2000)
DECIMALS_RANGE: Final = (0, 6)
OPTION_PATTERN: Final = "^[a-z0-9][a-z0-9_]{0,39}$"

# One JSON schema, read or written: the API's contract names each model once (D-079).
_STRICT = ConfigDict(extra="forbid", json_schema_mode_override="validation")
type Label = Annotated[str, Field(min_length=1, max_length=200)]
type Help = Annotated[str, Field(min_length=1, max_length=500)]
# Plain aliases, not `type` statements, so the contract inlines them rather than naming them.
Bound = Annotated[Decimal, Field(allow_inf_nan=False, max_digits=19, decimal_places=6)]
# Read back as it is stored, without empty keys.
FormCondition = Annotated[Condition, PlainSerializer(stored, return_type=dict[str, Any])]


class Option(BaseModel):
    model_config = _STRICT

    value: str = Field(pattern=OPTION_PATTERN, examples=["domestic"])
    label_en: Label | None = None
    label_ar: Label | None = None


class _Field(BaseModel):
    """At least one label is required. A required checkbox or switch must be on."""

    model_config = _STRICT

    key: str = Field(pattern=FACT_NAME_PATTERN, examples=["destination"])
    label_en: Label | None = None
    label_ar: Label | None = None
    help_en: Help | None = None
    help_ar: Help | None = None
    required: bool = False
    # Shown only when true; hidden fields are left out of the values.
    visible_when: FormCondition | None = None
    # Required, besides `required`, when true.
    required_when: FormCondition | None = None


class TextField(_Field):
    type: Literal[FieldType.TEXT]
    max_length: int = Field(200, ge=TEXT_LENGTH_RANGE[0], le=TEXT_LENGTH_RANGE[1])
    multiline: bool = False


class EmailField(_Field):
    type: Literal[FieldType.EMAIL]


class PhoneField(_Field):
    type: Literal[FieldType.PHONE]


class NumberField(_Field):
    type: Literal[FieldType.NUMBER]
    min: Bound | None = None
    max: Bound | None = None
    decimals: int = Field(0, ge=DECIMALS_RANGE[0], le=DECIMALS_RANGE[1])


class CurrencyField(_Field):
    """An amount in one of `currencies`. `is_amount` makes it the request's amount, which
    approval limits compare; one field at most may be."""

    type: Literal[FieldType.CURRENCY]
    currencies: list[Annotated[str, Field(pattern="^[A-Z]{3}$")]] = Field(
        min_length=1, max_length=MAX_CURRENCIES, examples=[["EGP"]]
    )
    min: Bound | None = None
    max: Bound | None = None
    is_amount: bool = False


class DateField(_Field):
    type: Literal[FieldType.DATE]


class TimeField(_Field):
    type: Literal[FieldType.TIME]


class DateRangeField(_Field):
    type: Literal[FieldType.DATE_RANGE]


class SelectField(_Field):
    type: Literal[FieldType.SELECT]
    options: list[Option] = Field(min_length=1, max_length=MAX_OPTIONS)
    searchable: bool = False


class MultiSelectField(_Field):
    type: Literal[FieldType.MULTI_SELECT]
    options: list[Option] = Field(min_length=1, max_length=MAX_OPTIONS)
    max_items: int | None = Field(None, ge=1, le=MAX_OPTIONS)


class RadioField(_Field):
    type: Literal[FieldType.RADIO]
    options: list[Option] = Field(min_length=1, max_length=MAX_RADIO_OPTIONS)


class CheckboxField(_Field):
    type: Literal[FieldType.CHECKBOX]


class SwitchField(_Field):
    type: Literal[FieldType.SWITCH]


class EmployeeField(_Field):
    """An active employee of the organization, by id."""

    type: Literal[FieldType.EMPLOYEE]


class DepartmentField(_Field):
    """An active department of the organization, by id."""

    type: Literal[FieldType.DEPARTMENT]


class FileField(_Field):
    """Files the requester uploaded for `approvals.attachment`, by id: a list, also of one."""

    type: Literal[FieldType.FILE]
    max_files: int = Field(1, ge=1, le=MAX_FILES)


type FormField = Annotated[
    TextField
    | EmailField
    | PhoneField
    | NumberField
    | CurrencyField
    | DateField
    | TimeField
    | DateRangeField
    | SelectField
    | MultiSelectField
    | RadioField
    | CheckboxField
    | SwitchField
    | EmployeeField
    | DepartmentField
    | FileField,
    Field(discriminator="type"),
]
type ChoiceField = SelectField | MultiSelectField | RadioField


class FormSection(BaseModel):
    model_config = _STRICT

    key: str = Field(pattern=FACT_NAME_PATTERN, examples=["trip"])
    title_en: Label | None = None
    title_ar: Label | None = None
    fields: list[FormField] = Field(min_length=1, max_length=MAX_FIELDS)


class FormSchema(BaseModel):
    """A draft may have no section yet; a published version has at least one."""

    model_config = _STRICT

    sections: list[FormSection] = Field(default_factory=list, max_length=MAX_SECTIONS)

    def all_fields(self) -> list[FormField]:
        return [field for section in self.sections for field in section.fields]
