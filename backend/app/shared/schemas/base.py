"""Base classes for API schemas (API_CONVENTIONS §3, §4, §9)."""

from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict, Field, ValidationInfo, field_validator
from pydantic_core import PydanticCustomError

VersionField = Field(ge=1, description="The version the client last read (D-030)")


class RequestSchema(BaseModel):
    """Create, Update, and action payloads. Unknown fields are rejected (SECURITY §10)."""

    model_config = ConfigDict(extra="forbid")


class ResponseSchema(BaseModel):
    """Read and ListItem schemas, built from ORM objects."""

    model_config = ConfigDict(from_attributes=True)


class UpdateSchema(RequestSchema):
    """A PATCH payload: an omitted field is unchanged, and null clears a nullable field.

    Subclasses declare every field optional and list the fields that cannot be cleared in
    `non_nullable`; sending null for one of them is a `required` field error.
    """

    non_nullable: ClassVar[frozenset[str]] = frozenset()

    version: int = VersionField

    @field_validator("*")
    @classmethod
    def _reject_null(cls, value: Any, info: ValidationInfo) -> Any:
        if value is None and info.field_name in cls.non_nullable:
            raise PydanticCustomError("null_not_allowed", "This field cannot be cleared")
        return value

    def changes(self) -> dict[str, Any]:
        """The fields the client sent, other than `version`."""
        return self.model_dump(exclude_unset=True, exclude={"version"})


class ActionRequest(RequestSchema):
    """The body of a state-transition action (`POST …/actions/{action}`)."""

    version: int = VersionField
