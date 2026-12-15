"""Public interface of `auth`, the only part other modules may import (ARCHITECTURE §6.2).

- `LoginEvent` and `LoginEventType`: the login history, which `audit` shows to administrators. The
  table is append-only (P1-13): nothing outside `auth` writes to it.
- `AuthSession`: the sign-in sessions, which `notifications` reads to push only to the devices of
  live ones (D-091). Nothing outside `auth` writes to them.
"""

from app.modules.auth.enums import LoginEventType
from app.modules.auth.models import AuthSession, LoginEvent

__all__ = ["AuthSession", "LoginEvent", "LoginEventType"]
