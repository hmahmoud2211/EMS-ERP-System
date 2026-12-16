"""Onboarding: the employee's record, first contract, personal details, and emergency contacts in
one request, so nothing is typed twice and nothing is left half done (Workflow D, D1; D-100).

It needs every permission the same steps need one by one: `employees.create` and
`employees.contracts.manage`, and `employees.personal_details.manage` for personal details or
emergency contacts.
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.permissions import AccessContext
from app.modules.employees.events import EMPLOYEE_ONBOARDED, EmployeeOnboarded
from app.modules.employees.models import Employee
from app.modules.employees.permissions import CONTRACTS_MANAGE, PERSONAL_DETAILS_MANAGE
from app.modules.employees.schemas.onboarding import OnboardingCreate
from app.modules.employees.services.base import EmployeeServiceBase
from app.modules.employees.services.contracts import ContractService
from app.modules.employees.services.emergency_contacts import EmergencyContactService
from app.modules.employees.services.employees import EmployeeService
from app.modules.employees.services.personal import PersonalDetailsService
from app.shared.services.encryption import SecretBox
from app.shared.services.outbox import emit
from app.shared.services.records import errors_under


class OnboardingService(EmployeeServiceBase):
    def __init__(self, session: AsyncSession, access: AccessContext, box: SecretBox) -> None:
        super().__init__(session, access)
        self.access = access
        self.box = box

    async def onboard(self, payload: OnboardingCreate) -> Employee:
        employees = EmployeeService(self.session, self.access)
        contracts = ContractService(self.session, await self.access.acting_under(CONTRACTS_MANAGE))
        personal = None
        if payload.personal_details is not None or payload.emergency_contacts:
            personal = await self.access.acting_under(PERSONAL_DETAILS_MANAGE)

        with errors_under("employee"):
            employee = await employees.add(payload.employee)
        terms = payload.contract.model_dump()
        terms["starts_on"] = terms["starts_on"] or employee.joined_on
        with errors_under("contract"):
            await contracts.add(employee, terms)
        if personal is not None:
            if payload.personal_details is not None:
                details = PersonalDetailsService(self.session, personal, self.box)
                with errors_under("personal_details"):
                    await details.add(employee.id, payload.personal_details)
            contacts = EmergencyContactService(self.session, personal)
            for contact in payload.emergency_contacts:
                await contacts.add(employee.id, contact)
        await emit(
            self.session,
            EMPLOYEE_ONBOARDED,
            EmployeeOnboarded(employee_id=employee.id),
            aggregate_id=employee.id,
            organization_id=employee.organization_id,
        )
        return await self._committed(employee.id)
