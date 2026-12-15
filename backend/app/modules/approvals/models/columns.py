"""Limits shared by the module's tables."""

from typing import Final

CODE_PATTERN: Final = "^[a-z][a-z0-9_]{1,59}$"
STEP_ORDER_RANGE: Final = (1, 30)
SLA_HOURS_RANGE: Final = (1, 2160)
COMMENT_MAX_LENGTH: Final = 2000
REFERENCE_MAX_LENGTH: Final = 64
