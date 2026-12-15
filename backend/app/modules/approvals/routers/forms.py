"""Form definitions and their versions: `/form-definitions`, `/form-versions` (D-090).

Reading them needs `approvals.workflows.view`, like the rest of the approval configuration.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.core.database import DbSession
from app.modules.approvals.repositories.specs import FORM_SPEC
from app.modules.approvals.routers.common import (
    CONFLICT_RESPONSES,
    TAGS,
    CanManageForms,
    CanViewWorkflows,
)
from app.modules.approvals.schemas.form_admin import (
    FormDefinitionCreate,
    FormDefinitionRead,
    FormDefinitionUpdate,
    FormVersionListItem,
    FormVersionRead,
)
from app.modules.approvals.schemas.forms import FormSchema
from app.modules.approvals.services.forms import FormService, version_read
from app.shared.schemas.pagination import ListResponse
from app.shared.services.query import ListQuery, ListQueryDependency

router = APIRouter(tags=TAGS)
list_query = ListQueryDependency(FORM_SPEC)
PREFIX = "/form-definitions"
VERSIONS = "/form-versions/{version_id}"


@router.get(PREFIX, name="approvals_list_forms", openapi_extra=list_query.openapi_extra)
async def list_forms(
    session: DbSession, access: CanViewWorkflows, query: Annotated[ListQuery, Depends(list_query)]
) -> ListResponse[FormDefinitionRead]:
    page = await FormService(session, access).page(query)
    return ListResponse[FormDefinitionRead].from_page(page, FormDefinitionRead)


@router.post(
    PREFIX,
    name="approvals_create_form",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_form(
    payload: FormDefinitionCreate, session: DbSession, access: CanManageForms
) -> FormDefinitionRead:
    """Creates the form with an empty draft, version 1."""
    return FormDefinitionRead.model_validate(await FormService(session, access).create(payload))


@router.get(f"{PREFIX}/{{definition_id}}", name="approvals_get_form")
async def get_form(
    definition_id: uuid.UUID, session: DbSession, access: CanViewWorkflows
) -> FormDefinitionRead:
    return FormDefinitionRead.model_validate(await FormService(session, access).get(definition_id))


@router.patch(
    f"{PREFIX}/{{definition_id}}", name="approvals_update_form", responses=CONFLICT_RESPONSES
)
async def update_form(
    definition_id: uuid.UUID,
    payload: FormDefinitionUpdate,
    session: DbSession,
    access: CanManageForms,
) -> FormDefinitionRead:
    """Names, and `active`: an inactive form takes no new requests."""
    service = FormService(session, access)
    return FormDefinitionRead.model_validate(await service.update(definition_id, payload))


@router.get(f"{PREFIX}/{{definition_id}}/versions", name="approvals_list_form_versions")
async def list_versions(
    definition_id: uuid.UUID, session: DbSession, access: CanViewWorkflows
) -> list[FormVersionListItem]:
    """Newest first."""
    versions = await FormService(session, access).versions_of(definition_id)
    return [FormVersionListItem.model_validate(version) for version in versions]


@router.post(
    f"{PREFIX}/{{definition_id}}/versions",
    name="approvals_create_form_draft",
    status_code=status.HTTP_201_CREATED,
    responses=CONFLICT_RESPONSES,
)
async def create_draft(
    definition_id: uuid.UUID, session: DbSession, access: CanManageForms
) -> FormVersionRead:
    """A new draft with the published version's sections. `409 approvals.draft_exists` if the form
    already has one."""
    return version_read(await FormService(session, access).create_draft(definition_id))


@router.get(VERSIONS, name="approvals_get_form_version")
async def get_version(
    version_id: uuid.UUID, session: DbSession, access: CanViewWorkflows
) -> FormVersionRead:
    return version_read(await FormService(session, access).version(version_id))


@router.put(
    f"{VERSIONS}/sections", name="approvals_replace_form_sections", responses=CONFLICT_RESPONSES
)
async def replace_sections(
    version_id: uuid.UUID, payload: FormSchema, session: DbSession, access: CanManageForms
) -> FormVersionRead:
    """Replaces a draft's sections. Every problem in the form is reported at once (`422`)."""
    return version_read(await FormService(session, access).replace_sections(version_id, payload))


@router.post(
    f"{VERSIONS}/actions/publish",
    name="approvals_publish_form_version",
    responses=CONFLICT_RESPONSES,
)
async def publish(
    version_id: uuid.UUID, session: DbSession, access: CanManageForms
) -> FormVersionRead:
    """Freezes the draft and retires the published version. New requests use it; existing ones
    keep theirs."""
    return version_read(await FormService(session, access).publish(version_id))
