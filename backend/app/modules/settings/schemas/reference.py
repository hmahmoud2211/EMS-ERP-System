"""Reference lists the app offers as choices."""

from pydantic import Field

from app.shared.schemas.base import ResponseSchema


class TimeZoneList(ResponseSchema):
    items: list[str] = Field(description="IANA names such as Africa/Cairo, sorted, with UTC")


class CurrencyRead(ResponseSchema):
    code: str = Field(description="ISO 4217", examples=["EGP"])
    name_en: str
    name_ar: str
    symbol: str
    minor_units: int = Field(description="How many decimals its amounts have")
    is_active: bool = Field(description="Whether it can be chosen for anything new")


class CurrencyList(ResponseSchema):
    items: list[CurrencyRead]
