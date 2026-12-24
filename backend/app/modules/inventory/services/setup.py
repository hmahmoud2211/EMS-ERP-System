"""What a new organization's catalogue starts with (D-161): usual units, and the equipment
categories of requirements §15. All of it can be renamed and taken out of use."""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.inventory.models import ProductCategory, UnitOfMeasure
from app.shared.services.tree import path_under

DEFAULT_UNITS: Final = (
    ("PCS", "Piece", "قطعة", 0),
    ("SET", "Set", "طقم", 0),
    ("BOX", "Box", "صندوق", 0),
    ("ROLL", "Roll", "لفة", 0),
    ("M", "Metre", "متر", 2),
    ("M2", "Square metre", "متر مربع", 2),
    ("KG", "Kilogram", "كيلوجرام", 3),
    ("L", "Litre", "لتر", 3),
    ("HOUR", "Hour", "ساعة", 2),
    ("DAY", "Day", "يوم", 2),
)
DEFAULT_CATEGORIES: Final = (
    ("PLC", "PLCs", "وحدات التحكم المنطقية المبرمجة"),
    ("SENSOR", "Sensors", "الحساسات"),
    ("FLOW", "Flow meters", "أجهزة قياس التدفق"),
    ("PRESSURE", "Pressure transmitters", "أجهزة إرسال الضغط"),
    ("PANEL", "Control panels", "لوحات التحكم"),
    ("VFD", "Variable frequency drives", "مغيرات التردد"),
    ("SERVER", "Servers", "الخوادم"),
    ("SWITCH", "Network switches", "محولات الشبكة"),
    ("ROUTER", "Routers", "أجهزة التوجيه"),
    ("ELECTRICAL", "Electrical components", "المكونات الكهربائية"),
    ("GATEWAY", "Industrial gateways", "البوابات الصناعية"),
    ("SPARE", "Spare parts", "قطع الغيار"),
)


async def set_up_catalogue(session: AsyncSession, organization_id: uuid.UUID) -> None:
    """In the transaction that creates the organization."""
    for code, name_en, name_ar, decimal_places in DEFAULT_UNITS:
        session.add(
            UnitOfMeasure(
                id=uuid.uuid7(),
                organization_id=organization_id,
                code=code,
                name_en=name_en,
                name_ar=name_ar,
                decimal_places=decimal_places,
            )
        )
    for code, name_en, name_ar in DEFAULT_CATEGORIES:
        category_id = uuid.uuid7()
        session.add(
            ProductCategory(
                id=category_id,
                organization_id=organization_id,
                code=code,
                name_en=name_en,
                name_ar=name_ar,
                path=path_under(None, category_id),
            )
        )
    await session.flush()
