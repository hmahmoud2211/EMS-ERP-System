"""The types of projects an organization has (requirements §13, D-135)."""

import uuid
from collections.abc import Mapping
from typing import ClassVar, Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.models import ProjectCategory
from app.shared.services.catalogs import CatalogService

# What an organization starts with. All of it can be renamed and taken out of use, and more added.
DEFAULT_CATEGORIES: Final = (
    ("BMS", "Building management systems", "أنظمة إدارة المباني"),
    ("SCADA", "SCADA", "أنظمة سكادا"),
    ("WATER", "Water and wastewater", "المياه والصرف الصحي"),
    ("AUTOMATION", "Industrial automation", "الأتمتة الصناعية"),
    ("ELECTRICAL", "Electrical systems", "الأنظمة الكهربائية"),
    ("IOT", "Internet of things", "إنترنت الأشياء"),
    ("AI", "Artificial intelligence", "الذكاء الاصطناعي"),
    ("DIGITAL-TWIN", "Digital twin", "التوأم الرقمي"),
    ("DATA-CENTER", "Data center", "مراكز البيانات"),
    ("SOFTWARE", "Software development", "تطوير البرمجيات"),
    ("MAINTENANCE", "Maintenance", "الصيانة"),
)


class ProjectCategoryService(CatalogService[ProjectCategory]):
    model = ProjectCategory
    constraints: ClassVar[Mapping[str, str]] = {
        "uq_project_categories_organization_id_code": "code"
    }


async def set_up_categories(session: AsyncSession, organization_id: uuid.UUID) -> None:
    """In the transaction that creates the organization."""
    for code, name_en, name_ar in DEFAULT_CATEGORIES:
        session.add(
            ProjectCategory(
                id=uuid.uuid7(),
                organization_id=organization_id,
                code=code,
                name_en=name_en,
                name_ar=name_ar,
            )
        )
    await session.flush()
