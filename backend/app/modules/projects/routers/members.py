"""Who works on a project: `/projects/{id}/members` (D-135). Each change returns all of them."""

import uuid

from fastapi import APIRouter, status

from app.modules.projects.routers.common import (
    CONFLICT_RESPONSES,
    ITEM,
    TAGS,
    MembersDesk,
    ViewDesk,
)
from app.modules.projects.schemas.members import (
    ProjectMemberAdd,
    ProjectMembers,
    ProjectMemberUpdate,
)
from app.modules.projects.services.members import MemberService

router = APIRouter(prefix=f"{ITEM}/members", tags=TAGS)
MEMBER = "/{member_id}"


@router.get("", name="projects_list_members")
async def list_members(project_id: uuid.UUID, desk: ViewDesk) -> ProjectMembers:
    return await MemberService(desk).list(project_id)


@router.post(
    "",
    name="projects_add_member",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def add_member(
    project_id: uuid.UUID, payload: ProjectMemberAdd, desk: MembersDesk
) -> ProjectMembers:
    """An active employee, once (`409 projects.already_member`), who is told."""
    return await MemberService(desk).add(project_id, payload)


@router.patch(MEMBER, name="projects_update_member", responses=CONFLICT_RESPONSES)
async def update_member(
    project_id: uuid.UUID, member_id: uuid.UUID, payload: ProjectMemberUpdate, desk: MembersDesk
) -> ProjectMembers:
    """`version` is the member's."""
    return await MemberService(desk).update(project_id, member_id, payload)


@router.delete(MEMBER, name="projects_remove_member", responses=CONFLICT_RESPONSES)
async def remove_member(
    project_id: uuid.UUID, member_id: uuid.UUID, desk: MembersDesk
) -> ProjectMembers:
    """`409 projects.member_has_tasks` while they have unfinished tasks there."""
    return await MemberService(desk).remove(project_id, member_id)
