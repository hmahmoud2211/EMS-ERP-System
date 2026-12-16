"""Constraint mapping, optimistic locking, and PATCH semantics (API_CONVENTIONS §3, §9)."""

import uuid
from typing import ClassVar

import pytest
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.error_handlers import field_detail
from app.core.exceptions import AppError, ErrorCode, FieldErrorCode
from app.core.request_context import locale_var
from app.shared.schemas.base import UpdateSchema
from app.shared.services.integrity import delete_unreferenced, guarded_write
from app.shared.services.records import errors_under
from app.shared.services.versioning import ensure_version
from tests.support.models import FixtureChild, FixtureParent

FIELDS = {
    "uq_fixture_parents_code": "code",
    "fk_fixture_children_parent_id_fixture_parents": "parent_id",
}


async def test_a_unique_violation_becomes_a_duplicate_record_on_its_field(
    db_session: AsyncSession,
) -> None:
    db_session.add(FixtureParent(code="SYN-1"))
    await db_session.flush()
    with pytest.raises(AppError) as caught:
        async with guarded_write(db_session, FIELDS):
            db_session.add(FixtureParent(code="SYN-1"))
    assert caught.value.code == "duplicate_record"
    assert caught.value.status_code == 409
    assert [(d.field, d.code) for d in caught.value.details] == [("code", "not_unique")]


async def test_a_foreign_key_violation_becomes_an_invalid_reference(
    db_session: AsyncSession,
) -> None:
    with pytest.raises(AppError) as caught:
        async with guarded_write(db_session, FIELDS):
            db_session.add(FixtureChild(parent_id=uuid.uuid7()))
    assert caught.value.code == "validation_error"
    assert [(d.field, d.code) for d in caught.value.details] == [("parent_id", "invalid_reference")]


async def test_an_unmapped_violation_propagates(db_session: AsyncSession) -> None:
    db_session.add(FixtureParent(code="SYN-2"))
    await db_session.flush()
    with pytest.raises(IntegrityError):
        async with guarded_write(db_session, {}):
            db_session.add(FixtureParent(code="SYN-2"))


async def test_a_failed_guarded_write_leaves_the_transaction_usable(
    db_session: AsyncSession,
) -> None:
    db_session.add(FixtureParent(code="SYN-3"))
    await db_session.flush()
    with pytest.raises(AppError):
        async with guarded_write(db_session, FIELDS):
            db_session.add(FixtureParent(code="SYN-3"))
    codes = (await db_session.execute(select(FixtureParent.code))).scalars().all()
    assert codes == ["SYN-3"]


async def test_deleting_a_referenced_record_is_record_in_use(db_session: AsyncSession) -> None:
    parent = FixtureParent(code="SYN-4")
    db_session.add(parent)
    await db_session.flush()
    db_session.add(FixtureChild(parent_id=parent.id))
    await db_session.flush()
    with pytest.raises(AppError) as caught:
        await delete_unreferenced(db_session, parent)
    assert (caught.value.code, caught.value.status_code) == ("record_in_use", 409)
    assert await db_session.get(FixtureParent, parent.id) is not None


async def test_deleting_an_unreferenced_record_removes_it(db_session: AsyncSession) -> None:
    parent = FixtureParent(code="SYN-5")
    db_session.add(parent)
    await db_session.flush()
    await delete_unreferenced(db_session, parent)
    assert await db_session.get(FixtureParent, parent.id) is None


def test_a_stale_version_reports_the_current_one_in_the_user_language() -> None:
    ensure_version(3, 3)
    token = locale_var.set("ar")
    try:
        with pytest.raises(AppError) as caught:
            ensure_version(4, 3)
    finally:
        locale_var.reset(token)
    assert caught.value.code == "version_conflict"
    detail = caught.value.details[0]
    assert (detail.field, detail.code, detail.params) == (
        "version",
        "out_of_range",
        {"current_version": 4},
    )
    assert detail.message == "الإصدار الحالي هو 4."


class SyntheticUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"code"})

    code: str | None = None
    note: str | None = None


def test_patch_keeps_omitted_fields_and_clears_nullable_ones() -> None:
    payload = SyntheticUpdate.model_validate({"version": 2, "note": None})
    assert payload.changes() == {"note": None}
    assert SyntheticUpdate.model_validate({"version": 2}).changes() == {}


def test_patch_rejects_null_for_a_field_that_cannot_be_cleared() -> None:
    with pytest.raises(ValidationError) as caught:
        SyntheticUpdate.model_validate({"version": 2, "code": None})
    assert [(e["loc"], e["type"]) for e in caught.value.errors()] == [
        (("code",), "null_not_allowed")
    ]


def test_patch_requires_a_positive_version() -> None:
    with pytest.raises(ValidationError):
        SyntheticUpdate.model_validate({"code": "SYN"})
    with pytest.raises(ValidationError):
        SyntheticUpdate.model_validate({"version": 0})


def test_a_part_of_a_request_names_its_fields_as_they_were_sent() -> None:
    details = [field_detail("ends_on", FieldErrorCode.REQUIRED, {"n": 1})]
    with pytest.raises(AppError) as caught, errors_under("contract"):
        raise AppError(ErrorCode.VALIDATION_ERROR, details=details)
    (detail,) = caught.value.details
    assert (detail.field, detail.code, detail.params) == (
        "contract.ends_on",
        "required",
        {"n": 1},
    )
    assert caught.value.code == "validation_error"

    with pytest.raises(AppError) as plain, errors_under("contract"):
        raise AppError(ErrorCode.NOT_FOUND)
    assert plain.value.details == []
