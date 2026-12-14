"""Public interface of `auth`, the only part other modules may import (ARCHITECTURE §6.2).

- `LoginEvent` and `LoginEventType`: the login history, which `audit` shows to administrators. The
  table is append-only (P1-13): nothing outside `auth` writes to it.
"""

from app.modules.auth.enums import LoginEventType
from app.modules.auth.models import LoginEvent

__all__ = ["LoginEvent", "LoginEventType"]
