"""What the synthetic people bring with them: the list of specializations and skills, and some
people's qualifications, certificates, experience, and skills (D-101). Whoever has some of a kind
already, or has left, is left alone."""

import uuid
from collections.abc import Sequence
from datetime import UTC, date, datetime, timedelta
from functools import partial
from typing import Any

from app.cli.seed.background_data import (
    CERTIFICATES,
    EXPERIENCE,
    PEOPLES_SKILLS,
    QUALIFICATIONS,
    SKILLS,
)
from app.cli.seed.data import Person
from app.cli.seed.profiles import employed_people, has_any
from app.cli.seed.seeding import Seeding
from app.modules.employees.models import Skill
from app.modules.employees.permissions import SKILLS_MANAGE, UPDATE
from app.modules.employees.schemas.background import (
    CertificationCreate,
    ExperienceCreate,
    QualificationCreate,
)
from app.modules.employees.schemas.skills import EmployeeSkillCreate, SkillCreate
from app.modules.employees.services.background import (
    CertificationService,
    EmployeeSkillService,
    ExperienceService,
    QualificationService,
)
from app.modules.employees.services.parts import PartService
from app.modules.employees.services.skills import SkillService
from app.shared.schemas.base import RequestSchema


async def seed_background(seeding: Seeding) -> None:
    skills = SkillService(seeding.session, seeding.access(SKILLS_MANAGE))
    for code, kind_of_skill, name_en, name_ar in SKILLS:
        payload = SkillCreate(code=code, kind=kind_of_skill, name_en=name_en, name_ar=name_ar)
        await seeding.ensure("skills", code, Skill, partial(skills.create, payload))
    for _, person, employee_id in await employed_people(seeding):
        for service, kind, payloads in _background(seeding, person):
            await _add(seeding, service, kind, employee_id, payloads)


def _background(
    seeding: Seeding, person: Person
) -> list[tuple[type[PartService[Any]], str, Sequence[RequestSchema]]]:
    qualification = QUALIFICATIONS.get(person.code)
    certificate = CERTIFICATES.get(person.code)
    years = EXPERIENCE.get(person.code)
    skills = [
        EmployeeSkillCreate(skill_id=seeding.ids[code], level=level)
        for code, level in PEOPLES_SKILLS.get(person.code, ())
    ]
    return [
        (
            QualificationService,
            "qualifications",
            [QualificationCreate(**qualification)] if qualification else [],
        ),
        (CertificationService, "certificates", [_certificate(certificate)] if certificate else []),
        (ExperienceService, "experiences", [_experience(*years)] if years else []),
        (EmployeeSkillService, "employee skills", skills),
    ]


def _certificate(values: Any) -> CertificationCreate:
    details = dict(values)
    expires_on = datetime.now(UTC).date() + timedelta(days=details.pop("expires_in"))
    return CertificationCreate(expires_on=expires_on, **details)


def _experience(first_year: int, last_year: int) -> ExperienceCreate:
    return ExperienceCreate(
        employer="Synthetic Controls Co.",
        job_title="Synthetic engineer",
        starts_on=date(first_year, 9, 1),
        ends_on=date(last_year, 11, 30),
    )


async def _add(
    seeding: Seeding,
    service: type[PartService[Any]],
    kind: str,
    employee_id: uuid.UUID,
    payloads: Sequence[RequestSchema],
) -> None:
    if not payloads or await has_any(seeding, service.model, employee_id):
        return
    parts = service(seeding.session, seeding.access(UPDATE))
    for payload in payloads:
        await parts.create(employee_id, payload)
        seeding.created[kind] += 1
