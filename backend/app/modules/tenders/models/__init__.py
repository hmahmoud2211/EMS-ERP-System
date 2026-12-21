"""The tenders module's tables (DATABASE_SCHEMA §17, D-129)."""

from app.modules.tenders.models.tenders import DEADLINE, TENDER, Tender, TenderDeadline

__all__ = ["DEADLINE", "TENDER", "Tender", "TenderDeadline"]
