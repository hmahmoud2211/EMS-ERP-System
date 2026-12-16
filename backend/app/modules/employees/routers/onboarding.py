"""Onboarding a new employee: `/api/v1/employee-onboardings` (Workflow D, step D1; D-100)."""

from fastapi import APIRouter, Request, Response, status

from app.core.database import DbSession
from app.core.resources import Resources
from app.modules.employees.routers.common import CONFLICT_RESPONSES, TAGS, CanCreate
from app.modules.employees.schemas.employees import EmployeeRead
from app.modules.employees.schemas.onboarding import OnboardingCreate
from app.modules.employees.services.onboarding import OnboardingService
from app.shared.http import set_location
from app.shared.services.encryption import secret_box_for

router = APIRouter(prefix="/employee-onboardings", tags=TAGS)


@router.post(
    "",
    name="employees_onboard_employee",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def onboard_employee(
    payload: OnboardingCreate,
    session: DbSession,
    access: CanCreate,
    *,
    resources: Resources,
    request: Request,
    response: Response,
) -> EmployeeRead:
    """The record, the first contract, and, where given, the personal details and emergency
    contacts: all of them, or none. Also needs `employees.contracts.manage`, and
    `employees.personal_details.manage` for the last two. Answers with the employee."""
    service = OnboardingService(session, access, secret_box_for(resources.settings))
    employee = await service.onboard(payload)
    set_location(request, response, "employees_get_employee", employee_id=employee.id)
    return EmployeeRead.model_validate(employee)
