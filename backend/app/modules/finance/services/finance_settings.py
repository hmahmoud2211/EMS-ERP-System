"""The organization's finance settings (D-095): the dual-control amount of SoD-02."""

from app.core.exceptions import FieldErrorCode
from app.modules.finance.models import FinanceSettings
from app.modules.finance.repositories.entries import PostingReads
from app.modules.finance.schemas.journals import FinanceSettingsRead, FinanceSettingsUpdate
from app.modules.finance.services.common import FinanceService, invalid, problem
from app.modules.finance.services.conversion import fits
from app.modules.organizations.interface import Organization
from app.shared.repositories.reference import get_currency
from app.shared.services.records import found


class FinanceSettingsService(FinanceService):
    async def get(self) -> FinanceSettingsRead:
        organization = await self.session.get_one(Organization, self.organization_id)
        settings = await PostingReads(self.session, self.organization_id).settings()
        threshold = settings.dual_control_threshold if settings else None
        return FinanceSettingsRead.of(organization.base_currency_code, threshold)

    async def replace(self, payload: FinanceSettingsUpdate) -> FinanceSettingsRead:
        await self.one_at_a_time("settings")
        organization = await self.session.get_one(Organization, self.organization_id)
        base = found(await get_currency(self.session, organization.base_currency_code))
        threshold = payload.dual_control_threshold
        if threshold is not None and not fits(threshold, base.minor_units):
            params = {"decimal_places": base.minor_units}
            code = FieldErrorCode.OUT_OF_RANGE
            invalid(problem("dual_control_threshold", code, "too_precise", params))
        settings = await PostingReads(self.session, self.organization_id).settings()
        if settings is None:
            settings = FinanceSettings(organization_id=self.organization_id)
            self.session.add(settings)
        settings.dual_control_threshold = threshold
        await self.session.commit()
        await self.session.refresh(settings)  # As the database keeps it, which is what is read.
        return await self.get()
