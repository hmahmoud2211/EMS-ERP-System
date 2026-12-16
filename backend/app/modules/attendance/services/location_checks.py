"""Comparing a check-in with the business locations (D-104), where the organization has turned
`attendance.location_check` on. Off, which is the default, whatever a device sends is ignored."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.attendance.enums import LocationUse, PlaceResult, WorkMode
from app.modules.attendance.exceptions import AttendanceError, attendance_error
from app.modules.attendance.permissions import LOCATION_FLAG
from app.modules.attendance.places import FoundPlace, find_place
from app.modules.attendance.schemas.checks import Position
from app.modules.attendance.schemas.settings import AttendanceSettingsRead
from app.modules.organizations.interface import BusinessLocation, find_all, mapped_locations
from app.shared.services.configuration import ConfigurationSource
from app.shared.services.records import ReferenceCheck


class LocationChecks:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID, use: LocationUse) -> None:
        self.session = session
        self.organization_id = organization_id
        self.use = use

    def asked_for(self, planned: WorkMode | None) -> LocationUse:
        """On a day planned as remote nobody has to be anywhere."""
        if self.use is LocationUse.REQUIRED and planned is WorkMode.REMOTE:
            return LocationUse.ASKED
        return self.use

    async def at_check_in(
        self, position: Position | None, mode: WorkMode, planned: WorkMode | None
    ) -> FoundPlace | None:
        """None: nothing is asked. `409` where the organization lets nobody check in elsewhere."""
        required = self.asked_for(planned) is LocationUse.REQUIRED
        if required and mode is WorkMode.REMOTE:
            raise attendance_error(AttendanceError.REMOTE_NOT_PLANNED)
        place = await self.at_check_out(position, mode)
        if required and place is not None and place.result is not PlaceResult.INSIDE:
            outside = place.result is PlaceResult.OUTSIDE
            raise attendance_error(
                AttendanceError.OUTSIDE_LOCATION if outside else AttendanceError.LOCATION_REQUIRED
            )
        return place

    async def at_check_out(self, position: Position | None, mode: WorkMode) -> FoundPlace | None:
        if self.use is LocationUse.OFF or mode is WorkMode.REMOTE:
            return None
        return find_place(position, await mapped_locations(self.session, self.organization_id))


async def location_checks(
    session: AsyncSession,
    organization_id: uuid.UUID,
    configuration: ConfigurationSource,
    settings: AttendanceSettingsRead,
) -> LocationChecks:
    """As the organization has them."""
    current = await configuration.for_organization(session, organization_id)
    use = LocationUse.OFF
    if current.flag(LOCATION_FLAG.key):
        use = LocationUse.REQUIRED if settings.location_required else LocationUse.ASKED
    return LocationChecks(session, organization_id, use)


async def check_locations(
    session: AsyncSession, organization_id: uuid.UUID, named: dict[str, uuid.UUID | None]
) -> None:
    """The locations a request names, by field: each is the organization's and active."""
    ids = {each for each in named.values() if each is not None}
    locations = await find_all(session, organization_id, BusinessLocation, ids)
    checks = ReferenceCheck()
    for field, location_id in named.items():
        if location_id is not None:
            checks.check(field, locations.get(location_id))
    checks.raise_if_any()
