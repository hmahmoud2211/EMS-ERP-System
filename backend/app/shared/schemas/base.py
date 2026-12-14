"""Base classes for API schemas (API_CONVENTIONS §4)."""

from pydantic import BaseModel, ConfigDict


class RequestSchema(BaseModel):
    """Create, Update, and action payloads. Unknown fields are rejected (SECURITY §10)."""

    model_config = ConfigDict(extra="forbid")


class ResponseSchema(BaseModel):
    """Read and ListItem schemas, built from ORM objects."""

    model_config = ConfigDict(from_attributes=True)
