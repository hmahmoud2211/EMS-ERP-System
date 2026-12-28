"""What the ledger knows a project by (D-095, D-135): its analytic account, which costs and income
are counted by. It is in use until the project is over."""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.finance.interface import SourceRef, keep_analytic_account
from app.modules.projects.enums import OVER
from app.modules.projects.models import PROJECT, Project


async def open_account(
    session: AsyncSession, organization_id: uuid.UUID, project_id: uuid.UUID, code: str, name: str
) -> uuid.UUID:
    return await _keep(session, organization_id, project_id, code, name, is_active=True)


async def follow_account(session: AsyncSession, project: Project) -> None:
    """After its name or its status changed."""
    is_active = project.status not in OVER
    await _keep(
        session,
        project.organization_id,
        project.id,
        project.number,
        project.name,
        is_active=is_active,
    )


async def retire_account(session: AsyncSession, project: Project) -> None:
    """Of a project that is deleted."""
    await _keep(
        session, project.organization_id, project.id, project.number, project.name, is_active=False
    )


async def _keep(
    session: AsyncSession,
    organization_id: uuid.UUID,
    project_id: uuid.UUID,
    code: str,
    name: str,
    *,
    is_active: bool,
) -> uuid.UUID:
    return await keep_analytic_account(
        session,
        organization_id,
        SourceRef(PROJECT, project_id),
        code=code,
        name_en=name,
        name_ar=None,
        is_active=is_active,
    )
