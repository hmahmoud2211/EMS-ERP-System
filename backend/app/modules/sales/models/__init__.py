"""The sales module's tables (DATABASE_SCHEMA §17, D-126)."""

from app.modules.sales.models.boq import LINE, SECTION, QuotationLine, QuotationSection
from app.modules.sales.models.quotations import QUOTATION, REVISION, Quotation, QuotationRevision

__all__ = [
    "LINE",
    "QUOTATION",
    "REVISION",
    "SECTION",
    "Quotation",
    "QuotationLine",
    "QuotationRevision",
    "QuotationSection",
]
