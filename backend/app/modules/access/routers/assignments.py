"""Role assignments: `/api/v1/role-assignments` (PERMISSIONS §1). Changes need step-up (§9)."""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.database import DbSession
from app.core.permissions import require_recent_authentication
from app.modules.access.repositories.specs import ASSIGNMENT_SPEC
from app.modules.access.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageAssignments,
    CanViewAssignments,
)
from app.modules.access.schemas.assignments import AssignmentCreate, AssignmentRead
from app.modules.access.services.assignments import AssignmentService
from app.shared.http import set_location
from app.shared.registries import get_registry
from app.shared.schemas.pagination import ListResponse
from app.shared.services.membership import MembershipsDependency
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(prefix="/role-assignments", tags=TAGS)
list_query = ListQueryDependency(ASSIGNMENT_SPEC)
STEP_UP = [Depends(require_recent_authentication)]


@router.get("", name="access_list_role_assignments", openapi_extra=list_query.openapi_extra)
async def list_role_assignments(
    session: DbSession,
    access: CanViewAssignments,
    memberships: MembershipsDependency,
    query: Annotated[ListQuery, Depends(list_query)],
) -> ListResponse[AssignmentRead]:
    """The active organization's assignments, revoked ones included (`revoked_at`). A narrow
    grant shows those of the accounts in its reach."""
    page = await AssignmentService(session, access, memberships).page(query)
    return ListResponse[AssignmentRead].from_page(page, AssignmentRead)


@router.get("/{assignment_id}", name="access_get_role_assignment")
async def get_role_assignment(
    assignment_id: uuid.UUID,
    session: DbSession,
    access: CanViewAssignments,
    memberships: MembershipsDependency,
) -> AssignmentRead:
    assignment = await AssignmentService(session, access, memberships).get(assignment_id)
    return AssignmentRead.model_validate(assignment)


@router.post(
    "",
    name="access_create_role_assignment",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
    dependencies=STEP_UP,
)
async def create_role_assignment(
    payload: AssignmentCreate,
    session: DbSession,
    access: CanManageAssignments,
    memberships: MembershipsDependency,
    *,
    request: Request,
    response: Response,
) -> AssignmentRead:
    """Never to yourself; platform administration roles only by a super admin (SoD-06)."""
    standing = get_registry(request.app).project_standing
    assignment = await AssignmentService(session, access, memberships, standing).create(payload)
    set_location(request, response, "access_get_role_assignment", assignment_id=assignment.id)
    return AssignmentRead.model_validate(assignment)


@router.post(
    "/{assignment_id}/actions/revoke",
    name="access_revoke_role_assignment",
    responses=CONFLICT_RESPONSES,
    dependencies=STEP_UP,
)
async def revoke_role_assignment(
    assignment_id: uuid.UUID,
    session: DbSession,
    access: CanManageAssignments,
    memberships: MembershipsDependency,
) -> AssignmentRead:
    """Ends the assignment now; the record stays. Revoking twice is `409`."""
    service = AssignmentService(session, access, memberships)
    return AssignmentRead.model_validate(await service.revoke(assignment_id))
