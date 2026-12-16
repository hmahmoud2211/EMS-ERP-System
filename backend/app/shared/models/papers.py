"""Records with papers: a signed contract, or the scan of a certificate (D-101).

`file_ids` is what the record was given, so a change of its papers is a change of the record, with
its own version and audit event. `files` are those same files as the file service keeps them.
"""

import uuid
from typing import Any

from sqlalchemy import ARRAY, Uuid
from sqlalchemy.orm import Mapped, declared_attr, foreign, mapped_column, relationship

from app.shared.models.files import StoredFile


class PapersMixin:
    file_ids: Mapped[list[uuid.UUID]] = mapped_column(
        ARRAY(Uuid(as_uuid=True)), server_default="{}", sort_order=80
    )

    @declared_attr
    def files(cls) -> Mapped[list[StoredFile]]:  # noqa: N805  # SQLAlchemy passes the class.
        """In the order they were uploaded."""
        model: Any = cls
        return relationship(
            primaryjoin=lambda: (
                (foreign(StoredFile.entity_id) == model.id)
                & (StoredFile.organization_id == model.organization_id)
                & (StoredFile.entity_type == model.__audit__.entity_type)
            ),
            order_by=StoredFile.id,
            viewonly=True,
            lazy="raise",
        )
