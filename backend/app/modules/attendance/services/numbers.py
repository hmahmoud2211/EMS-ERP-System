"""How corrections and overtime requests are numbered, until the organization chooses otherwise
(D-088, D-104)."""

from typing import Final

from app.modules.attendance.models import CORRECTION, OVERTIME
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

CORRECTION_NUMBERS: Final = DocumentType(
    CORRECTION, NumberFormat("COR-{YYYY}-", 5, ResetPolicy.YEARLY)
)
OVERTIME_NUMBERS: Final = DocumentType(OVERTIME, NumberFormat("OVT-{YYYY}-", 5, ResetPolicy.YEARLY))
