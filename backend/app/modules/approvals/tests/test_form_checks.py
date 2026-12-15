"""The dynamic-form language: what a form version may hold, before it is saved (Rule §14, D-090)."""

from typing import Any

import pytest
from pydantic import ValidationError
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.modules.approvals.schemas.forms import FormSchema
from app.modules.approvals.services.form_checks import FormChecker
from app.modules.approvals.tests.requests import PURPOSE, form_schema, section
from app.shared.models.reference import Currency

F0 = "sections.0.fields.0"
F1 = "sections.0.fields.1"
CHOICES = [{"value": "domestic", "label_en": "Domestic"}, {"value": "abroad", "label_en": "Abroad"}]
TRIP = {"key": "trip", "type": "radio", "label_en": "Trip", "options": CHOICES}


async def _problems(session: AsyncSession, schema: dict[str, Any]) -> set[tuple[str, str]]:
    with pytest.raises(AppError) as caught:
        await FormChecker(session).check(FormSchema.model_validate(schema))
    assert caught.value.code == "validation_error"
    return {(detail.field, detail.code) for detail in caught.value.details}


def _field(key: str, kind: str = "text", **settings: Any) -> dict[str, Any]:
    return {"key": key, "type": kind, "label_en": key.title()} | settings


async def test_a_form_using_every_allowlisted_type_passes(db_session: AsyncSession) -> None:
    money = {"currencies": ["EGP", "USD"], "is_amount": True, "min": "1", "max": "50000"}
    schema = form_schema(
        _field("destination", max_length=120, multiline=True),
        _field("contact", "email"),
        _field("mobile", "phone"),
        _field("nights", "number", min="1", max="30"),
        _field("budget", "currency", **money),
        _field("leaves_on", "date"),
        _field("meeting_at", "time"),
        _field("stay", "date_range"),
        _field("airline", "select", options=CHOICES, searchable=True),
        _field("extras", "multi_select", options=CHOICES, max_items=2),
        TRIP,
        _field("insured", "checkbox"),
        _field("visa", "switch", visible_when={"field": "trip", "op": "eq", "value": "abroad"}),
        _field("backup", "employee", required_when={"field": "visa", "op": "eq", "value": True}),
        _field("charged_to", "department"),
        _field("quotes", "file", max_files=10, required=True),
    )
    await FormChecker(db_session).check(FormSchema.model_validate(schema))


@pytest.mark.parametrize(
    "field",
    [
        _field("secret", "password"),  # Never allowlisted.
        _field("quotes", "file", max_files=0),
        _field("quotes", "file", max_files=11),
        _field("script", "javascript"),
        _field("title") | {"onChange": "alert(1)"},  # No extra settings.
        _field("Bad Key"),
        {"key": "untyped", "label_en": "Untyped"},
        _field("pick", "select", options=[]),
        _field("pick", "radio", options=[{"value": f"o{i}", "label_en": "O"} for i in range(11)]),
        _field("budget", "currency", currencies=[]),
        _field("nights", "number", decimals=7),
        _field("ratio", "number", max="Infinity"),
        _field("note", max_length=2001),
    ],
)
def test_the_schema_refuses_what_is_not_allowlisted(field: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        FormSchema.model_validate(form_schema(field))


def test_a_section_needs_a_field_and_a_form_has_ten_sections_at_most() -> None:
    with pytest.raises(ValidationError):
        FormSchema.model_validate({"sections": [{"key": "empty", "fields": []}]})
    eleven = [section(PURPOSE, key=f"s{i}") for i in range(11)]
    with pytest.raises(ValidationError):
        FormSchema.model_validate({"sections": eleven})


async def test_keys_are_unique_and_not_reserved(db_session: AsyncSession) -> None:
    schema = {
        "sections": [
            section(_field("purpose"), _field("amount"), key="one"),
            section(_field("purpose"), _field("currency_code"), key="one"),
        ]
    }
    assert await _problems(db_session, schema) == {
        ("sections.0.fields.1.key", "invalid_choice"),
        ("sections.1.key", "not_unique"),
        ("sections.1.fields.0.key", "not_unique"),
        ("sections.1.fields.1.key", "invalid_choice"),
    }


async def test_labels_options_and_bounds_must_fit(db_session: AsyncSession) -> None:
    unlabelled = [{"value": "a", "label_en": "A"}, {"value": "a"}]
    schema = form_schema(
        {"key": "nameless", "type": "text"},
        _field("pick", "multi_select", options=unlabelled, max_items=3),
        _field("nights", "number", min="5", max="1"),
        _field("budget", "currency", currencies=["EGP"], min="10", max="9"),
    )
    assert await _problems(db_session, schema) == {
        (f"{F0}.label_en", "required"),
        (f"{F0}.label_ar", "required"),
        (f"{F1}.options.1.value", "not_unique"),
        (f"{F1}.options.1.label_en", "required"),
        (f"{F1}.max_items", "out_of_range"),
        ("sections.0.fields.2.max", "out_of_range"),
        ("sections.0.fields.3.max", "out_of_range"),
    }


async def test_one_amount_field_at_most_in_active_currencies(db_session: AsyncSession) -> None:
    await db_session.execute(update(Currency).where(Currency.code == "USD").values(is_active=False))
    schema = form_schema(
        _field("budget", "currency", currencies=["EGP", "USD"], is_amount=True),
        _field("extra", "currency", currencies=["ZZZ"], is_amount=True),
    )
    assert await _problems(db_session, schema) == {
        (f"{F0}.currencies.1", "invalid_choice"),
        (f"{F1}.is_amount", "not_unique"),
        (f"{F1}.currencies.0", "invalid_choice"),
    }


@pytest.mark.parametrize(
    ("condition", "problem"),
    [
        # A later field, the field itself, and an unknown one are not facts yet.
        ({"field": "visa", "op": "eq", "value": True}, "field"),
        ({"field": "later", "op": "eq", "value": "x"}, "field"),
        ({"field": "nowhere", "op": "eq", "value": "x"}, "field"),
        # A date and a file can't be tested; a choice needs one of its options; a switch a boolean.
        ({"field": "leaves_on", "op": "eq", "value": "2026-01-01"}, "field"),
        ({"field": "quotes", "op": "eq", "value": "x"}, "field"),
        ({"field": "trip", "op": "eq", "value": "space"}, "value"),
        ({"field": "trip", "op": "gt", "value": "abroad"}, "op"),
        ({"field": "insured", "op": "eq", "value": "yes"}, "value"),
        # `amount` is never a field's fact: the request's amount is tested in step conditions.
        ({"field": "amount", "op": "gt", "value": "1", "currency": "EGP"}, "field"),
    ],
)
async def test_conditions_test_only_earlier_fields_as_they_fit(
    db_session: AsyncSession, condition: dict[str, Any], problem: str
) -> None:
    schema = form_schema(
        _field("leaves_on", "date"),
        _field("quotes", "file"),
        TRIP,
        _field("insured", "checkbox"),
        _field("visa", "switch", visible_when=condition),
        _field("later"),
    )
    (found,) = await _problems(db_session, schema)
    assert found[0] == f"sections.0.fields.4.visible_when.{problem}"


async def test_required_when_is_checked_like_visible_when(db_session: AsyncSession) -> None:
    abroad = {"field": "trip", "op": "eq", "value": "abroad"}
    unknown = {"all": [abroad, {"field": "x", "op": "eq", "value": "y"}]}
    schema = form_schema(TRIP, _field("visa", "switch", required_when=unknown))
    assert await _problems(db_session, schema) == {
        (f"{F1}.required_when.all.1.field", "invalid_choice")
    }
