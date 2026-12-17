"""Synthetic activity codes, to fill timesheets in with (D-109). Examples: each organization enters
its own."""

from functools import partial
from typing import Final

from app.cli.seed.seeding import Seeding
from app.modules.timesheets.models import ActivityCode
from app.modules.timesheets.permissions import ACTIVITIES_MANAGE
from app.modules.timesheets.schemas.activities import ActivityCodeCreate
from app.modules.timesheets.services.activities import ActivityCodeService

# Code: its names in English and in Arabic.
ACTIVITIES: Final = {
    "SYN-DESIGN": ("Synthetic design", "تصميم تجريبي"),
    "SYN-PROGRAMMING": ("Synthetic programming", "برمجة تجريبية"),
    "SYN-COMMISSIONING": ("Synthetic commissioning", "تشغيل واختبار تجريبي"),
    "SYN-SITE": ("Synthetic site work", "عمل موقعي تجريبي"),
    "SYN-ADMIN": ("Synthetic administration", "أعمال إدارية تجريبية"),
}


async def seed_timesheets(seeding: Seeding) -> None:
    service = ActivityCodeService(seeding.session, seeding.access(ACTIVITIES_MANAGE))
    for code, (name_en, name_ar) in ACTIVITIES.items():
        payload = ActivityCodeCreate(code=code, name_en=name_en, name_ar=name_ar)
        await seeding.ensure("activity codes", code, ActivityCode, partial(service.create, payload))
