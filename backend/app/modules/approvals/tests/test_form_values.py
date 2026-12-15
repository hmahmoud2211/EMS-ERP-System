"""A request's values against its form: each type's form, visibility, and requirement (D-090)."""

from decimal import Decimal
from typing import Any

import pytest
from pydantic import TypeAdapter
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError
from app.modules.access.tests.factories import AccessRecords
from app.modules.approvals.schemas.forms import FormField, FormSchema
from app.modules.approvals.services.field_values import Invalid, parse
from app.modules.approvals.services.form_values import FormValues
from app.modules.approvals.tests.requests import form_schema
from app.modules.approvals.tests.support import Staff
from app.modules.employees.tests.factories import suspend

MINOR_UNITS = {"EGP": 2, "USD": 2, "JPY": 0}
CHOICES = [{"value": "domestic", "label_en": "Domestic"}, {"value": "abroad", "label_en": "Abroad"}]
FILE_A = "0190a1b2-0000-7000-8000-00000000000a"
FILE_B = "0190a1b2-0000-7000-8000-00000000000b"
_FIELD: TypeAdapter[FormField] = TypeAdapter(FormField)


def _field(kind: str, **settings: Any) -> FormField:
    return _FIELD.validate_python({"key": "value", "type": kind, "label_en": "Value"} | settings)


def _money(amount: Any, currency: str = "EGP") -> dict[str, Any]:
    return {"amount": amount, "currency": currency}


ACCEPTED = [
    (_field("text"), "  Cairo office  ", "Cairo office"),
    (_field("email"), " someone@example.com ", "someone@example.com"),
    (_field("phone"), "+20 100 000 0000", "+20 100 000 0000"),
    (_field("number", decimals=2), "12.50", "12.50"),
    (_field("number"), 7, "7"),
    (_field("currency", currencies=["EGP"]), _money("1500.5"), _money("1500.5")),
    (_field("currency", currencies=["JPY"]), _money(3000, "JPY"), _money("3000", "JPY")),
    (_field("date"), "2026-02-28", "2026-02-28"),
    (_field("time"), "23:59", "23:59"),
    (
        _field("date_range"),
        {"start": "2026-03-01", "end": "2026-03-01"},
        {"start": "2026-03-01", "end": "2026-03-01"},
    ),
    (_field("select", options=CHOICES), "abroad", "abroad"),
    (_field("radio", options=CHOICES), "domestic", "domestic"),
    (_field("multi_select", options=CHOICES), ["abroad", "domestic"], ["abroad", "domestic"]),
    (_field("checkbox"), True, True),
    (_field("switch"), False, False),
    (
        _field("employee"),
        "0190A1B2-0000-7000-8000-000000000001",
        "0190a1b2-0000-7000-8000-000000000001",
    ),
    (_field("file", max_files=2), [FILE_A.upper(), FILE_B], [FILE_A, FILE_B]),
]

REFUSED = [
    (_field("text", max_length=5), "too long", None, "too_long"),
    (_field("text"), 12, None, "invalid_format"),
    (_field("email"), "not-an-address", None, "invalid_format"),
    (_field("phone"), "call me", None, "invalid_format"),
    # Floats are refused, even where the decimals would fit (API_CONVENTIONS §10).
    (_field("number", decimals=2), 1.5, None, "invalid_format"),
    (_field("number"), True, None, "invalid_format"),
    (_field("number", decimals=1), "1.25", None, "invalid_format"),
    (_field("number"), "NaN", None, "invalid_format"),
    (_field("number", min="1", max="10"), "11", None, "out_of_range"),
    (_field("currency", currencies=["EGP"]), _money("1.005"), "amount", "invalid_format"),
    (_field("currency", currencies=["EGP"]), _money("-1"), "amount", "out_of_range"),
    (_field("currency", currencies=["EGP"], max="100"), _money("101"), "amount", "out_of_range"),
    (_field("currency", currencies=["EGP"]), _money("5", "USD"), "currency", "invalid_choice"),
    (_field("currency", currencies=["EGP"]), {"amount": "5"}, None, "invalid_format"),
    (_field("date"), "2026-02-30", None, "invalid_format"),
    (_field("date"), "28/02/2026", None, "invalid_format"),
    (_field("time"), "24:00", None, "invalid_format"),
    (_field("date_range"), {"start": "2026-03-02", "end": "2026-03-01"}, "end", "out_of_range"),
    (_field("date_range"), {"start": "2026-03-01", "end": "x"}, "end", "invalid_format"),
    (_field("select", options=CHOICES), "space", None, "invalid_choice"),
    (_field("multi_select", options=CHOICES), ["abroad", "abroad"], None, "invalid_format"),
    (_field("multi_select", options=CHOICES), "abroad", None, "invalid_format"),
    (
        _field("multi_select", options=CHOICES, max_items=1),
        ["abroad", "domestic"],
        None,
        "out_of_range",
    ),
    (_field("checkbox"), "true", None, "invalid_format"),
    (_field("department"), "not-an-id", None, "invalid_format"),
    (_field("file"), FILE_A, None, "invalid_format"),  # A list, also of one.
    (_field("file"), ["not-an-id"], None, "invalid_format"),
    (_field("file", max_files=2), [FILE_A, FILE_A.upper()], None, "invalid_format"),
    (_field("file"), [FILE_A, FILE_B], None, "out_of_range"),
]


@pytest.mark.parametrize(("field", "value", "expected"), ACCEPTED)
def test_each_type_takes_its_form(field: FormField, value: Any, expected: Any) -> None:
    assert parse(field, value, MINOR_UNITS) == expected


@pytest.mark.parametrize(("field", "value", "part", "code"), REFUSED)
def test_each_type_refuses_what_does_not_fit(
    field: FormField, value: Any, part: str | None, code: str
) -> None:
    with pytest.raises(Invalid) as caught:
        parse(field, value, MINOR_UNITS)
    assert (caught.value.part, caught.value.code) == (part, code)


TRIP_FORM = FormSchema.model_validate(
    form_schema(
        {"key": "destination", "type": "text", "label_en": "Destination", "required": True},
        {"key": "trip", "type": "radio", "label_en": "Trip", "options": CHOICES},
        {
            "key": "passport",
            "type": "text",
            "label_en": "Passport",
            "visible_when": {"field": "trip", "op": "eq", "value": "abroad"},
            "required": True,
        },
        {"key": "insured", "type": "switch", "label_en": "Insured"},
        {
            "key": "insurer",
            "type": "text",
            "label_en": "Insurer",
            "required_when": {"field": "insured", "op": "eq", "value": True},
            "visible_when": {"not": {"field": "insured", "op": "eq", "value": False}},
        },
        {"key": "agree", "type": "checkbox", "label_en": "I agree", "required": True},
        {
            "key": "budget",
            "type": "currency",
            "label_en": "Budget",
            "currencies": ["EGP", "USD"],
            "is_amount": True,
        },
    )
)


async def _errors(
    session: AsyncSession, org: AccessRecords, raw: dict[str, Any], *, complete: bool = True
) -> set[tuple[str, str]]:
    with pytest.raises(AppError) as caught:
        await FormValues(session, org.organization_id).clean(TRIP_FORM, raw, complete=complete)
    return {(detail.field, detail.code) for detail in caught.value.details}


async def test_a_complete_request_keeps_visible_values_and_its_amount(
    db_session: AsyncSession, org_a: AccessRecords
) -> None:
    raw = {
        "destination": "Aswan",
        "trip": "domestic",
        "passport": "A1234567",  # Hidden while the trip is domestic: dropped.
        "insured": True,
        "insurer": "Synthetic insurer",
        "agree": True,
        "budget": _money("2500.75"),
    }
    clean = await FormValues(db_session, org_a.organization_id).clean(TRIP_FORM, raw, complete=True)
    assert clean.values == {k: v for k, v in raw.items() if k != "passport"}
    assert (clean.amount, clean.currency_code) == (Decimal("2500.75"), "EGP")


async def test_a_submission_needs_every_required_visible_field(
    db_session: AsyncSession, org_a: AccessRecords
) -> None:
    raw = {"destination": "  ", "trip": "abroad", "insured": True, "agree": False}
    assert await _errors(db_session, org_a, raw) == {
        ("values.destination", "required"),
        ("values.passport", "required"),  # Shown, and required, once the trip is abroad.
        ("values.insurer", "required"),  # Required while insured.
        ("values.agree", "required"),  # A required checkbox must be on.
    }


async def test_unknown_neither_shows_nor_requires_a_field(
    db_session: AsyncSession, org_a: AccessRecords
) -> None:
    """With no trip chosen the passport is hidden, so not required. An unanswered switch is
    unknown too: the insurer, shown only while insurance is not off, stays hidden."""
    raw = {"destination": "Luxor", "insurer": "Dropped", "agree": True}
    clean = await FormValues(db_session, org_a.organization_id).clean(TRIP_FORM, raw, complete=True)
    assert clean.values == {"destination": "Luxor", "agree": True}
    assert clean.amount is None


async def test_a_switch_turned_off_is_known(db_session: AsyncSession, org_a: AccessRecords) -> None:
    form_values = FormValues(db_session, org_a.organization_id)
    raw = {"destination": "Luxor", "insured": False, "insurer": "Dropped", "agree": True}
    clean = await form_values.clean(TRIP_FORM, raw, complete=True)
    assert clean.values == {"destination": "Luxor", "insured": False, "agree": True}
    schema = FormSchema.model_validate(
        form_schema(
            {"key": "insured", "type": "switch", "label_en": "Insured"},
            {
                "key": "why_not",
                "type": "text",
                "label_en": "Why not",
                "required_when": {"field": "insured", "op": "eq", "value": False},
            },
        )
    )
    with pytest.raises(AppError) as caught:
        await form_values.clean(schema, {"insured": False}, complete=True)
    assert [(d.field, d.code) for d in caught.value.details] == [("values.why_not", "required")]


async def test_a_draft_may_be_partial_but_never_malformed(
    db_session: AsyncSession, org_a: AccessRecords
) -> None:
    form_values = FormValues(db_session, org_a.organization_id)
    assert (await form_values.clean(TRIP_FORM, {}, complete=False)).values == {}
    raw = {"trip": "space", "budget": _money("10", "JPY"), "surprise": "x"}
    assert await _errors(db_session, org_a, raw, complete=False) == {
        ("values.trip", "invalid_choice"),
        ("values.budget.currency", "invalid_choice"),
        ("values.surprise", "unknown_field"),
    }


async def test_people_and_departments_must_be_active_in_the_organization(
    db_session: AsyncSession, staff: Staff, org_a: AccessRecords, org_b: AccessRecords
) -> None:
    schema = FormSchema.model_validate(
        form_schema(
            {"key": "backup", "type": "employee", "label_en": "Backup"},
            {"key": "stand_in", "type": "employee", "label_en": "Stand-in"},
            {"key": "outsider", "type": "employee", "label_en": "Outsider"},
            {"key": "charged_to", "type": "department", "label_en": "Charged to"},
            {"key": "elsewhere", "type": "department", "label_en": "Elsewhere"},
        )
    )
    active, suspended = await staff.person(), await staff.person()
    await suspend(db_session, suspended.employee_id)
    outsider = await Staff(db_session, staff.factories, org_b).person()
    raw = {
        "backup": str(active.employee_id),
        "stand_in": str(suspended.employee_id),
        "outsider": str(outsider.employee_id),
        "charged_to": str(org_a.department_id),
        "elsewhere": str(org_b.department_id),
    }
    with pytest.raises(AppError) as caught:
        await FormValues(db_session, org_a.organization_id).clean(schema, raw, complete=True)
    assert {(d.field, d.code) for d in caught.value.details} == {
        ("values.stand_in", "invalid_reference"),
        ("values.outsider", "invalid_reference"),
        ("values.elsewhere", "invalid_reference"),
    }
