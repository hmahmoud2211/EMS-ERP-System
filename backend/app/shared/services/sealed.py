"""Numbers the application seals: national IDs and bank accounts (SECURITY §8, D-100, D-101).

A sealed number opens only for the record it was sealed for. It can't be searched, sorted, or
compared in the database.
"""

import logging
import uuid
from dataclasses import dataclass
from enum import StrEnum

from app.core.exceptions import AppError
from app.shared.services.encryption import SealedValueError, SecretBox

logger = logging.getLogger("ems.sealed")


@dataclass(frozen=True, slots=True)
class SealedNumber:
    # `<table>.<name>`. Changing it makes every number sealed so far unreadable.
    name: str
    # The module's error for one that can't be opened any more.
    unreadable: StrEnum

    def _context(self, record_id: uuid.UUID) -> bytes:
        return f"{self.name}:".encode() + record_id.bytes

    def seal(self, box: SecretBox, record_id: uuid.UUID, number: str) -> bytes:
        return box.seal(number.encode(), self._context(record_id))

    def open(self, box: SecretBox, record_id: uuid.UUID, sealed: bytes) -> str:
        """`409` when it can't be opened any more."""
        try:
            return box.open(sealed, self._context(record_id)).decode()
        except SealedValueError as error:
            # The key is gone from DATA_ENCRYPTION_KEYS, or the value is damaged.
            extra = {"sealed": self.name, "record_id": str(record_id)}
            logger.error("A sealed number can't be opened", extra=extra)
            raise AppError(self.unreadable, status_code=409) from error
