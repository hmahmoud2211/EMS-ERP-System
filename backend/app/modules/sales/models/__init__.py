"""The sales module's tables (DATABASE_SCHEMA §17, D-126)."""

from app.modules.sales.models.boq import LINE, SECTION, QuotationLine, QuotationSection
from app.modules.sales.models.pdfs import PDF, QuotationPdf
from app.modules.sales.models.quotations import QUOTATION, REVISION, Quotation, QuotationRevision

__all__ = [
    "LINE",
    "PDF",
    "QUOTATION",
    "REVISION",
    "SECTION",
    "Quotation",
    "QuotationLine",
    "QuotationPdf",
    "QuotationRevision",
    "QuotationSection",
]
