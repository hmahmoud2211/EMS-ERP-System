"""How timesheets are numbered, until the organization chooses otherwise (D-088, D-109)."""

from typing import Final

from app.modules.timesheets.models import TIMESHEET
from app.shared.services.numbering import DocumentType, NumberFormat, ResetPolicy

TIMESHEET_NUMBERS: Final = DocumentType(
    TIMESHEET, NumberFormat("TSH-{YYYY}-", 5, ResetPolicy.YEARLY)
)
