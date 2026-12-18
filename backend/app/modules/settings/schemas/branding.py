"""The organization's brand colours and logo: `/branding` (DESIGN_SYSTEM §6, D-074, D-127).

The server checks only the format. The app checks contrast against each theme's surfaces and falls
back to its default colour when a brand colour isn't readable.
"""

import uuid
from typing import Annotated

from pydantic import AfterValidator, Field, StringConstraints

from app.shared.schemas.base import RequestSchema, ResponseSchema

Color = Annotated[
    str,
    StringConstraints(strip_whitespace=True, pattern=r"^#[0-9A-Fa-f]{6}$"),
    AfterValidator(str.upper),
    Field(examples=["#0B5FFF"]),
]


class BrandingRead(ResponseSchema):
    primary_color: str | None
    secondary_color: str | None
    # `/files/{logo_file_id}/download-url` gives it; null while there is none.
    logo_file_id: uuid.UUID | None


class BrandingUpdate(RequestSchema):
    """`null` keeps the app's default colour."""

    primary_color: Color | None
    secondary_color: Color | None


class LogoUpdate(RequestSchema):
    file_id: uuid.UUID = Field(description="The caller's upload for `settings.logo`")
