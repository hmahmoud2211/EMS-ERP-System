"""Fixtures for the command-line tools (D-075): the commands run on the test's session.

Their commits become savepoints, so nothing they create outlives the test. Every value is synthetic.
"""

from typing import Final

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.cli.inputs import Inputs
from app.cli.runtime import Runtime
from app.core.config import Settings
from app.main import build_registry

PASSWORD: Final = "copper-harbour-41-lantern"
ADMIN: Final = {
    "EMS_ADMIN_EMAIL": "First.Admin@ems-test.example",
    "EMS_ADMIN_NAME": "Synthetic First Admin",
    "EMS_ADMIN_PASSWORD": PASSWORD,
}
ORGANIZATION: Final = {
    "EMS_ORGANIZATION_CODE": "syn-first",
    "EMS_ORGANIZATION_NAME_EN": "Synthetic First Organization",
    "EMS_ORGANIZATION_COUNTRY": "EG",
    "EMS_ORGANIZATION_CURRENCY": "EGP",
    "EMS_ORGANIZATION_TIMEZONE": "Africa/Cairo",
    "EMS_ORGANIZATION_LOCALE": "en",
    "EMS_ORGANIZATION_FISCAL_MONTH": "1",
}


def given(**values: str) -> Inputs:
    """Inputs from these environment values only, as in a script without a terminal."""
    return Inputs(values, interactive=False)


@pytest.fixture
def runtime(settings: Settings, db_session: AsyncSession) -> Runtime:
    return Runtime(settings, db_session, build_registry())
