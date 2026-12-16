"""Schemas for personal details and emergency contacts, which have their own permissions (D-100).

The national ID goes in and never comes back here: a response says only whether there is one. Not
even its last digits, because beside a date of birth they leave few numbers to guess from.
"""

from datetime import date, datetime
from typing import Annotated, ClassVar, Final

from pydantic import Field, StringConstraints

from app.modules.employees.enums import Gender, MaritalStatus, Relationship
from app.modules.employees.schemas.background import PartRead
from app.modules.employees.schemas.shared import PlainNumber
from app.shared.schemas.base import RequestSchema, ResponseSchema, UpdateSchema
from app.shared.schemas.fields import Address, CountryCode, Email, Name, Phone

MAX_EMERGENCY_CONTACTS: Final = 5


NationalId = Annotated[PlainNumber, StringConstraints(pattern=r"^[A-Za-z0-9]{5,30}$")]


class ContactDetailsInput(RequestSchema):
    """How to reach the employee privately. Everyone may change their own."""

    personal_email: Email | None = None
    personal_phone: Phone | None = None
    home_address: Address | None = None


class ContactDetailsUpdate(ContactDetailsInput, UpdateSchema):
    """Null clears a field."""

    version: int = Field(ge=0, description="The version last read: 0 while nothing is recorded")


class PersonalDetailsInput(ContactDetailsInput):
    national_id: NationalId | None = Field(
        default=None, description="The number on the national ID card, or the passport's"
    )
    date_of_birth: date | None = None
    gender: Gender | None = None
    marital_status: MaritalStatus | None = None
    nationality_code: CountryCode | None = None


class PersonalDetailsUpdate(PersonalDetailsInput, ContactDetailsUpdate):
    """Null clears a field. An omitted `national_id` stays as it is."""


class PersonalDetailsRead(ResponseSchema):
    """`version` is 0 while nothing is recorded."""

    has_national_id: bool
    date_of_birth: date | None
    gender: Gender | None
    marital_status: MaritalStatus | None
    nationality_code: str | None
    personal_email: str | None
    personal_phone: str | None
    home_address: str | None
    version: int
    updated_at: datetime | None


class NationalIdRead(ResponseSchema):
    national_id: str | None


class EmergencyContactCreate(RequestSchema):
    name: Name
    relationship: Relationship
    phone: Phone
    other_phone: Phone | None = None


class EmergencyContactUpdate(UpdateSchema):
    non_nullable: ClassVar[frozenset[str]] = frozenset({"name", "relationship", "phone"})

    name: Name | None = None
    relationship: Relationship | None = None
    phone: Phone | None = None
    other_phone: Phone | None = None


class EmergencyContactRead(PartRead):
    name: str
    relationship: Relationship
    phone: str
    other_phone: str | None


class EmergencyContactList(ResponseSchema):
    """In the order they were added."""

    items: list[EmergencyContactRead]
