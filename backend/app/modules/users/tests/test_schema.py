"""Database rules for accounts: lower-case unique emails and allowlisted values."""

import uuid
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.users.models import User
from tests.support.constraints import insert, violated_constraint


def _user(**overrides: Any) -> User:
    values: dict[str, Any] = {
        "id": uuid.uuid7(),
        "email": f"schema-{uuid.uuid7()}@example.test",
        "display_name": "Synthetic Schema User",
    }
    return User(**(values | overrides))


async def test_emails_are_unique_in_lower_case(db_session: AsyncSession) -> None:
    await insert(db_session, _user(email="same@example.test"))
    duplicate = await violated_constraint(db_session, _user(email="same@example.test"))
    assert duplicate == "uq_users_email"
    upper = await violated_constraint(db_session, _user(email="Upper@Example.test"))
    assert upper == "ck_users_email_lower_case"


@pytest.mark.parametrize(
    ("column", "value"),
    [("status", "locked"), ("user_type", "robot"), ("preferred_locale", "fr")],
)
async def test_allowlisted_values(db_session: AsyncSession, column: str, value: str) -> None:
    violated = await violated_constraint(db_session, _user(**{column: value}))
    assert violated == f"ck_users_{column}"


async def test_failure_counts_are_never_negative(db_session: AsyncSession) -> None:
    violated = await violated_constraint(db_session, _user(failed_login_count=-1))
    assert violated == "ck_users_failed_login_count_not_negative"
