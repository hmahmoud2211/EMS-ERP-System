"""The record that a document is linked to (D-125)."""

import uuid
from typing import Annotated, Final

from pydantic import StringConstraints

from app.modules.documents.models.links import RECORD_TYPE_MAX_LENGTH
from app.shared.schemas.base import RequestSchema

RECORD_TYPE_PATTERN: Final = r"^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$"
type RecordType = Annotated[
    str, StringConstraints(max_length=RECORD_TYPE_MAX_LENGTH, pattern=RECORD_TYPE_PATTERN)
]


class LinkTo(RequestSchema):
    """A record of another module, such as a customer (`crm.customer`), that the caller may
    change."""

    record_type: RecordType
    record_id: uuid.UUID
