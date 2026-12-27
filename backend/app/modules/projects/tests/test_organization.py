"""What projects are to the organization's structure (D-135): the types it starts with, and the
departments and branches that stay while projects of theirs aren't over."""

import json
from pathlib import Path

import httpx
import pytest
from sqlalchemy import select

from app.core.i18n import SUPPORTED_LOCALES, has_message
from app.modules.organizations.interface import usage
from app.modules.projects.enums import OVER, ProjectStatus
from app.modules.projects.exceptions import ProjectError
from app.modules.projects.models import ProjectCategory
from app.modules.projects.permissions import PERMISSIONS
from app.modules.projects.repositories.usage import USAGE_CHECKS
from app.modules.projects.services.categories import DEFAULT_CATEGORIES, set_up_categories
from app.modules.projects.services.notices import NOTIFICATION_TYPES
from app.modules.projects.tests.support import CATEGORIES, Delivery
from tests.support.access import Caller
from tests.support.api import error_code

MODULE = Path(__file__).parents[1]
LOCALES = sorted(SUPPORTED_LOCALES)


async def test_an_organization_starts_with_the_types_of_projects(delivery: Delivery) -> None:
    await set_up_categories(delivery.session, delivery.organization_id)
    statement = select(ProjectCategory.code).where(
        ProjectCategory.organization_id == delivery.organization_id
    )
    codes = set((await delivery.session.execute(statement)).scalars())
    assert codes == {code for code, _, _ in DEFAULT_CATEGORIES}
    assert len(codes) == 11


async def test_a_type_with_projects_is_retired_not_deleted(
    client: httpx.AsyncClient, delivery: Delivery, manager: Caller
) -> None:
    category_id = await delivery.category(code="SYN-USED")
    await delivery.project(await delivery.person(), category_id=category_id)
    kept = await client.delete(f"{CATEGORIES}/{category_id}", headers=manager.headers)
    assert error_code(kept) == (409, "record_in_use")
    taken = await client.post(
        CATEGORIES, json={"code": "SYN-USED", "name_en": "Again"}, headers=manager.headers
    )
    assert error_code(taken) == (409, "duplicate_record")
    retired = await client.post(
        f"{CATEGORIES}/{category_id}/actions/deactivate",
        json={"version": 1},
        headers=manager.headers,
    )
    assert retired.json()["status"] == "inactive"


@pytest.mark.parametrize("status", list(ProjectStatus))
async def test_the_structure_stays_while_a_project_is_not_over(
    delivery: Delivery, status: ProjectStatus
) -> None:
    await delivery.project(await delivery.person(), status)
    records = {
        usage.ORGANIZATION: delivery.organization_id,
        usage.BRANCH: delivery.branch_id,
        usage.DEPARTMENT: delivery.department_id,
    }
    for target, record_id in records.items():
        in_use = await USAGE_CHECKS[target](delivery.session, delivery.organization_id, record_id)
        assert in_use is (status not in OVER), target


@pytest.mark.parametrize("locale", LOCALES)
def test_every_error_permission_and_notice_has_a_message(locale: str) -> None:
    for code in ProjectError:
        assert has_message(f"errors.{code}", locale), code
    for definition in PERMISSIONS:
        assert has_message(f"permissions.{definition.code}", locale), definition.code
    for kind in NOTIFICATION_TYPES:
        for part in ("title", "body", "preview"):
            assert has_message(f"notifications.{kind.code}.{part}", locale), kind.code


def test_both_catalogs_have_the_same_keys() -> None:
    def keys(node: dict[str, object], prefix: str = "") -> set[str]:
        found: set[str] = set()
        for name, value in node.items():
            path = f"{prefix}{name}"
            found |= keys(value, f"{path}.") if isinstance(value, dict) else {path}
        return found

    catalogs = [
        json.loads((MODULE / "locales" / f"{locale}.json").read_text()) for locale in LOCALES
    ]
    assert keys(catalogs[0]) == keys(catalogs[1])
