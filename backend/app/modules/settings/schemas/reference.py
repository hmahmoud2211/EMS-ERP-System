"""Reference lists the app offers as choices."""

from pydantic import Field

from app.shared.schemas.base import ResponseSchema


class TimeZoneList(ResponseSchema):
    items: list[str] = Field(description="IANA names such as Africa/Cairo, sorted, with UTC")
