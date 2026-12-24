"""What an operation of the stock is recorded for (D-170)."""

import uuid
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Source:
    """A record of another module, such as a goods receipt."""

    type: str
    id: uuid.UUID
