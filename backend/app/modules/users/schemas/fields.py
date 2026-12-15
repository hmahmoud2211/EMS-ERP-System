"""Password fields. Passwords are never trimmed or changed, and never echoed in errors."""

from typing import Annotated, Final

from pydantic import Field, StringConstraints

# No policy may allow less (SECURITY §3.1); the account's own minimum is checked by the service.
PASSWORD_MIN_LENGTH: Final = 10
PASSWORD_MAX_LENGTH: Final = 128

# A password being set: the absolute length limits. The account's policy may ask for more.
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
