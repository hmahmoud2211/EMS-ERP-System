"""What a new organization's CRM starts with (requirements §11, D-122): the default pipeline, and a
few lead sources and reasons for losing. All of it can be renamed, reordered, and taken out of use.
"""

import uuid
from typing import Final

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.crm.enums import StageOutcome
from app.modules.crm.models import LeadSource, LostReason, PipelineStage

DEFAULT_STAGES: Final = (
    ("New lead", "عميل محتمل جديد", StageOutcome.OPEN, 10),
    ("Contacted", "تم التواصل", StageOutcome.OPEN, 20),
    ("Qualified", "مؤهل", StageOutcome.OPEN, 40),
    ("Technical evaluation", "التقييم الفني", StageOutcome.OPEN, 50),
    ("Quotation", "عرض السعر", StageOutcome.OPEN, 60),
    ("Negotiation", "التفاوض", StageOutcome.OPEN, 80),
    ("Won", "فوز", StageOutcome.WON, 100),
    ("Lost", "خسارة", StageOutcome.LOST, 0),
)
DEFAULT_SOURCES: Final = (
    ("Referral", "توصية"),
    ("Existing customer", "عميل حالي"),
    ("Website", "الموقع الإلكتروني"),
    ("Phone call", "مكالمة هاتفية"),
    ("Exhibition", "معرض"),
    ("Tender announcement", "إعلان مناقصة"),
)
DEFAULT_LOST_REASONS: Final = (
    ("Price", "السعر"),
    ("Another supplier was chosen", "اختيار مورد آخر"),
    ("Technical requirements not met", "عدم استيفاء المتطلبات الفنية"),
    ("Delivery time", "مدة التوريد"),
    ("The project was cancelled", "إلغاء المشروع"),
    ("No answer", "عدم الرد"),
)


async def set_up_pipeline(session: AsyncSession, organization_id: uuid.UUID) -> None:
    """In the transaction that creates the organization."""
    for position, (name_en, name_ar, outcome, probability) in enumerate(DEFAULT_STAGES, start=1):
        session.add(
            PipelineStage(
                id=uuid.uuid7(),
                organization_id=organization_id,
                name_en=name_en,
                name_ar=name_ar,
                outcome=outcome,
                position=position,
                probability=probability,
            )
        )
    lists = ((LeadSource, DEFAULT_SOURCES), (LostReason, DEFAULT_LOST_REASONS))
    for model, names in lists:
        for name_en, name_ar in names:
            session.add(
                model(
                    id=uuid.uuid7(),
                    organization_id=organization_id,
                    name_en=name_en,
                    name_ar=name_ar,
                )
            )
    await session.flush()
