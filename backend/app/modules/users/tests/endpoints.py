"""Every permission-checked endpoint of the module, with a valid request for it (D-057).

The `/me` routes need only a signed-in user; `test_me_api.py` covers them.
"""

import uuid
from typing import Any

from app.modules.users import permissions
from app.modules.users.tests.factories import UserRecords
from tests.support.api import Endpoint

type UserEndpoint = Endpoint[UserRecords]

USERS = "/api/v1/users"
_USER = f"{USERS}/{{id}}"
_ACTIONS = f"{_USER}/actions"


def placeholder_records() -> UserRecords:
    return UserRecords(uuid.uuid7())


def new_account(_: UserRecords | None = None) -> dict[str, Any]:
    return {
        "email": "New.Account@Example.test",
        "display_name": "Synthetic New Account",
        "password": "amber-harbor-lantern",
        "preferred_locale": "ar",
        "timezone": "Africa/Cairo",
    }


def _version(_: UserRecords) -> dict[str, Any]:
    return {"version": 1}


ENDPOINTS: list[UserEndpoint] = [
    Endpoint("GET", USERS, permissions.VIEW, "user"),
    Endpoint("GET", _USER, permissions.VIEW, "user"),
    Endpoint("POST", USERS, permissions.CREATE, "user", new_account),
    Endpoint("PATCH", _USER, permissions.UPDATE, "user", lambda _: {"version": 1, "phone": None}),
    Endpoint(
        "POST",
        f"{_ACTIONS}/suspend",
        permissions.SUSPEND,
        "user",
        lambda _: {"version": 1, "reason": "Synthetic reason"},
    ),
    Endpoint("POST", f"{_ACTIONS}/reactivate", permissions.SUSPEND, "user", _version),
    Endpoint("POST", f"{_ACTIONS}/unlock", permissions.UNLOCK, "user", _version),
    Endpoint("POST", f"{_ACTIONS}/revoke-sessions", permissions.REVOKE_SESSIONS, "user"),
    Endpoint("POST", f"{_ACTIONS}/reset-mfa", permissions.RESET_MFA, "user", _version),
]
