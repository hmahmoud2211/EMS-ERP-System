"""Password fields. Passwords are never trimmed or changed, and never echoed in errors."""

from typing import Annotated, Final

from pydantic import Field, StringConstraints

PASSWORD_MIN_LENGTH: Final = 12
PASSWORD_MAX_LENGTH: Final = 128

# A password being set: the policy's length rules (SECURITY §3.1).
NewPassword = Annotated[
    str,
    StringConstraints(min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH),
    Field(json_schema_extra={"format": "password", "writeOnly": True}),
]
# A password being checked: any non-empty value up to the maximum, so old passwords still work.
CurrentPassword = Annotated[
    str,
    StringConstraints(min_length=1, max_length=PASSWORD_MAX_LENGTH),
    Field(json_schema_extra={"format": "password", "writeOnly": True}),
]

# A sign-in email: stored in lower case, so it is unique however it is typed.
AccountEmail = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
]
