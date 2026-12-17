"""Queries for request types and generic requests. Repositories never commit (Rule §11)."""

import uuid
from collections.abc import Collection

from sqlalchemy import Select, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.approvals.enums import VersionStatus
from app.modules.approvals.models import (
    FormDefinition,
    FormVersion,
    GenericRequest,
    RequestType,
    WorkflowDefinition,
    WorkflowVersion,
)
from app.modules.organizations.interface import Department, departments_over
from app.shared.services.query import ListQuery, Page, paginate


class RequestRepository:
    def __init__(self, session: AsyncSession, organization_id: uuid.UUID) -> None:
        self.session = session
        self.organization_id = organization_id

    def _types(self) -> Select[RequestType]:
        return select(RequestType).where(RequestType.organization_id == self.organization_id)

    async def type_page(self, query: ListQuery) -> Page[RequestType]:
        return await paginate(self.session, self._types(), query)

    async def request_type(self, type_id: uuid.UUID) -> RequestType | None:
        statement = self._types().where(RequestType.id == type_id)
        return (await self.session.execute(statement)).scalar_one_or_none()

    async def types_by_id(self, type_ids: Collection[uuid.UUID]) -> dict[uuid.UUID, RequestType]:
        if not type_ids:
            return {}
        statement = self._types().where(RequestType.id.in_(type_ids))
        return {row.id: row for row in (await self.session.execute(statement)).scalars()}

    async def available(
        self, department_path: str | None, type_id: uuid.UUID | None = None
    ) -> list[tuple[RequestType, uuid.UUID | None]]:
        """Active request types for whoever works in the department with this path, whose workflow
        is active and published, with the published version of their form, which a generic request
        type must have: the catalog, in display order."""
        departments = select(Department.id).where(
            Department.organization_id == self.organization_id, departments_over(department_path)
        )
        published_workflow = (
            select(WorkflowVersion.id)
            .where(
                WorkflowVersion.workflow_definition_id == RequestType.workflow_definition_id,
                WorkflowVersion.status == VersionStatus.PUBLISHED,
            )
            .exists()
        )
        statement = (
            select(RequestType, FormVersion.id)
            .join(WorkflowDefinition, WorkflowDefinition.id == RequestType.workflow_definition_id)
            .outerjoin(FormDefinition, FormDefinition.id == RequestType.form_definition_id)
            .outerjoin(
                FormVersion,
                (FormVersion.form_definition_id == FormDefinition.id)
                & (FormVersion.status == VersionStatus.PUBLISHED),
            )
            .where(
                RequestType.organization_id == self.organization_id,
                RequestType.active,
                or_(
                    RequestType.department_id.is_(None), RequestType.department_id.in_(departments)
                ),
                WorkflowDefinition.active,
                published_workflow,
                (RequestType.form_definition_id.is_(None))
                | (FormDefinition.active & FormVersion.id.is_not(None)),
            )
            .order_by(RequestType.display_order, RequestType.code)
        )
        if type_id is not None:
            statement = statement.where(RequestType.id == type_id)
        return [(row[0], row[1]) for row in await self.session.execute(statement)]

    def _requests(self) -> Select[GenericRequest]:
        return select(GenericRequest).where(GenericRequest.organization_id == self.organization_id)

    def requests_of(self, requester_id: uuid.UUID) -> Select[GenericRequest]:
        return self._requests().where(GenericRequest.requester_user_id == requester_id)

    async def request_page(self, requester_id: uuid.UUID, query: ListQuery) -> Page[GenericRequest]:
        return await paginate(self.session, self.requests_of(requester_id), query)

    async def generic_request(
        self, request_id: uuid.UUID, *, lock: bool = False
    ) -> GenericRequest | None:
        statement = self._requests().where(GenericRequest.id == request_id)
        if lock:
            statement = statement.with_for_update().execution_options(populate_existing=True)
        return (await self.session.execute(statement)).scalar_one_or_none()

    def add(self, record: RequestType | GenericRequest) -> None:
        self.session.add(record)

    async def delete(self, record: GenericRequest) -> None:
        await self.session.delete(record)
        await self.session.flush()
