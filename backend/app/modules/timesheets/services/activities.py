"""What an organization's employees can spend their time on (D-109)."""

from collections.abc import Mapping
from typing import ClassVar

from app.modules.timesheets.models import ActivityCode
from app.shared.services.catalogs import CatalogService


class ActivityCodeService(CatalogService[ActivityCode]):
    model = ActivityCode
    constraints: ClassVar[Mapping[str, str]] = {"uq_activity_codes_organization_id_code": "code"}
