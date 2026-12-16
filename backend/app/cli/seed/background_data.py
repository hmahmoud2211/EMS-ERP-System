"""What the synthetic people bring with them (D-101). All of it is made up: no real university,
board, employer, or certificate."""

from collections.abc import Mapping
from typing import Any, Final

from app.modules.employees.enums import QualificationLevel, SkillKind, SkillLevel

_FIELD, _SKILL = SkillKind.SPECIALIZATION, SkillKind.SKILL

# (code, kind, English name, Arabic name). Examples: the organization keeps its own list.
SKILLS: Final = (
    ("SYN-F-SCADA", _FIELD, "Synthetic SCADA", "سكادا تجريبي"),
    ("SYN-F-BMS", _FIELD, "Synthetic building management", "إدارة مبانٍ تجريبية"),
    ("SYN-F-WATER", _FIELD, "Synthetic water treatment", "معالجة مياه تجريبية"),
    ("SYN-S-PLC", _SKILL, "Synthetic PLC programming", "برمجة PLC تجريبية"),
    ("SYN-S-COMM", _SKILL, "Synthetic commissioning", "اختبار وتشغيل تجريبي"),
)

# Each person's: (skill, level), by the person's code.
PEOPLES_SKILLS: Final[Mapping[str, tuple[tuple[str, SkillLevel], ...]]] = {
    "SYN-E002": (("SYN-F-BMS", SkillLevel.EXPERT), ("SYN-F-WATER", SkillLevel.ADVANCED)),
    "SYN-E003": (("SYN-F-SCADA", SkillLevel.EXPERT), ("SYN-S-PLC", SkillLevel.ADVANCED)),
    "SYN-E004": (("SYN-F-SCADA", SkillLevel.INTERMEDIATE), ("SYN-S-PLC", SkillLevel.INTERMEDIATE)),
    "SYN-E008": (("SYN-S-COMM", SkillLevel.ADVANCED),),
}

QUALIFICATIONS: Final[Mapping[str, Mapping[str, Any]]] = {
    "SYN-E002": {
        "level": QualificationLevel.MASTER,
        "title": "Synthetic MSc in Electrical Engineering",
        "institution": "Synthetic University",
        "completed_year": 2009,
    },
    "SYN-E003": {
        "level": QualificationLevel.BACHELOR,
        "title": "Synthetic BSc in Automation",
        "institution": "Synthetic University",
        "completed_year": 2012,
    },
    "SYN-E004": {
        "level": QualificationLevel.BACHELOR,
        "title": "Synthetic BSc in Mechatronics",
        "institution": "Synthetic Institute",
        "completed_year": 2019,
    },
    "SYN-E008": {
        "level": QualificationLevel.DIPLOMA,
        "title": "Synthetic Diploma in Electrical Maintenance",
        "institution": "Synthetic Institute",
        "completed_year": 2015,
    },
}

# `expires_in`: days from the day the seed runs, so that a reminder of one is soon due.
CERTIFICATES: Final[Mapping[str, Mapping[str, Any]]] = {
    "SYN-E003": {
        "name": "Synthetic SCADA Certificate",
        "issuer": "Synthetic Board",
        "credential_number": "SYN-CERT-0003",
        "expires_in": 400,
    },
    "SYN-E008": {
        "name": "Synthetic Electrical Safety Permit",
        "issuer": "Synthetic Board",
        "credential_number": "SYN-CERT-0008",
        "expires_in": 20,
    },
}

# (first year, last year), of one earlier job.
EXPERIENCE: Final[Mapping[str, tuple[int, int]]] = {
    "SYN-E002": (2009, 2025),
    "SYN-E003": (2013, 2025),
    "SYN-E008": (2016, 2025),
}
