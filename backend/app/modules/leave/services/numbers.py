"""How leave is numbered, until the organization chooses otherwise (D-088, D-107)."""

from typing import Final

from app.modules.leave.models import LEAVE_REQUEST
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

LEAVE_NUMBERS: Final = DocumentType(
    LEAVE_REQUEST, NumberFormat("LVE-{YYYY}-", 5, ResetPolicy.YEARLY)
)
