"""Synthetic work schedules: shifts, a rota at a plant, and an office week with a day at home, for
one person each (D-103). Examples, not rules: no law or contract says these hours. Whoever has a
schedule already, or has left, is left alone; the others work the working week."""

from functools import partial
from typing import Any, Final

from app.cli.seed.data import JOINED_ON
from app.cli.seed.profiles import employed_people, has_any
from app.cli.seed.seeding import Seeding
from app.modules.attendance.models import ScheduleAssignment, Shift, WorkSchedule
from app.modules.attendance.permissions import SCHEDULES_MANAGE
from app.modules.attendance.schemas.assignments import ScheduleAssignmentCreate
from app.modules.attendance.schemas.shifts import ShiftCreate
from app.modules.attendance.schemas.work_schedules import WorkScheduleCreate
from app.modules.attendance.services.schedule_assignments import ScheduleAssignmentService
from app.modules.attendance.services.shifts import ShiftService
from app.modules.attendance.services.work_schedules import WorkScheduleService

# (code, English name, Arabic name, start, end, minutes of break)
SHIFTS: Final = (
    ("SYN-OFFICE", "Synthetic office hours", "ساعات المكتب التجريبية", "09:00", "17:00", 60),
    ("SYN-DAY", "Synthetic day shift", "وردية نهارية تجريبية", "08:00", "20:00", 60),
    ("SYN-NIGHT", "Synthetic night shift", "وردية ليلية تجريبية", "20:00", "08:00", 60),
)
# Each with its days: (day, shift, work mode). Weekdays are ISO: Monday is 1, Sunday is 7.
SCHEDULES: Final[dict[str, tuple[dict[str, Any], tuple[tuple[int, str, str], ...]]]] = {
    "SYN-HYBRID": (
        {"name_en": "Synthetic hybrid week", "name_ar": "أسبوع مختلط تجريبي"},
        (*((day, "SYN-OFFICE", "office") for day in (7, 1, 2, 3)), (4, "SYN-OFFICE", "remote")),
    ),
    # A day, a night, and two days off, also on holidays.
    "SYN-ROTA": (
        {
            "name_en": "Synthetic four-day rota",
            "name_ar": "مناوبة أربعة أيام تجريبية",
            "cycle_days": 4,
            "cycle_starts_on": JOINED_ON,
            "follows_holidays": False,
        },
        ((1, "SYN-DAY", "site"), (2, "SYN-NIGHT", "site")),
    ),
}
# Employee code: (schedule, business location)
WHO_WORKS_WHAT: Final[dict[str, tuple[str, str | None]]] = {
    "SYN-E004": ("SYN-HYBRID", None),
    "SYN-E008": ("SYN-ROTA", "SYN-PLANT"),
}


async def seed_attendance(seeding: Seeding) -> None:
    access, ids = seeding.access(SCHEDULES_MANAGE), seeding.ids
    shifts = ShiftService(seeding.session, access)
    for code, name_en, name_ar, start, end, rest in SHIFTS:
        shift = ShiftCreate(
            code=code,
            name_en=name_en,
            name_ar=name_ar,
            start_time=start,
            end_time=end,
            break_minutes=rest,
        )
        await seeding.ensure("shifts", code, Shift, partial(shifts.create, shift))
    schedules = WorkScheduleService(seeding.session, access)
    for code, (terms, worked) in SCHEDULES.items():
        days = [
            {"day": day, "shift_id": ids[shift_code], "work_mode": mode}
            for day, shift_code, mode in worked
        ]
        schedule = WorkScheduleCreate.model_validate({"code": code, "days": days} | terms)
        add_schedule = partial(schedules.create, schedule)
        await seeding.ensure("work schedules", code, WorkSchedule, add_schedule)
    await _assign(seeding)


async def _assign(seeding: Seeding) -> None:
    service = ScheduleAssignmentService(seeding.session, seeding.access(SCHEDULES_MANAGE))
    for _, person, employee_id in await employed_people(seeding):
        given = WHO_WORKS_WHAT.get(person.code)
        if given is None or await has_any(seeding, ScheduleAssignment, employee_id):
            continue
        schedule, location = given
        payload = ScheduleAssignmentCreate(
            employee_ids=[employee_id],
            work_schedule_id=seeding.ids[schedule],
            starts_on=JOINED_ON,
            business_location_id=seeding.ids[location] if location else None,
        )
        await service.assign(payload)
        seeding.created["schedule assignments"] += 1
