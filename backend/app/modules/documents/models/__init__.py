"""The documents module's tables (DATABASE_SCHEMA §11, D-092)."""

from app.modules.documents.models.catalogs import DocumentCategory, RetentionPolicy
from app.modules.documents.models.documents import DOCUMENT_TYPE, Document, DocumentVersion
from app.modules.documents.models.folders import DocumentFolder
from app.modules.documents.models.links import DocumentLink

__all__ = [
    "DOCUMENT_TYPE",
    "Document",
    "DocumentCategory",
    "DocumentFolder",
    "DocumentLink",
    "DocumentVersion",
    "RetentionPolicy",
]
