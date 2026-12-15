"""Access declarations shared by the module's routers (API_CONVENTIONS §17)."""

from typing import Annotated, Any

from fastapi import Depends
from pydantic import BaseModel

from app.core.exceptions import error_responses
from app.core.permissions import AccessContext, require_permission
from app.modules.approvals import permissions
from app.shared.schemas.pagination import ListResponse, PageInfo
from app.shared.services.query import Page

TAGS: list[str | Any] = ["approvals"]
CONFLICT_RESPONSES = error_responses(409, 422)

CanAct = Annotated[AccessContext, Depends(require_permission(permissions.TASKS_ACT))]
CanViewRequests = Annotated[AccessContext, Depends(require_permission(permissions.REQUESTS_VIEW))]
CanViewWorkflows = Annotated[AccessContext, Depends(require_permission(permissions.WORKFLOWS_VIEW))]
CanManageWorkflows = Annotated[
    AccessContext, Depends(require_permission(permissions.WORKFLOWS_MANAGE))
]
CanCreateRequests = Annotated[
    AccessContext, Depends(require_permission(permissions.REQUESTS_CREATE))
]
CanManageRequestTypes = Annotated[
    AccessContext, Depends(require_permission(permissions.REQUEST_TYPES_MANAGE))
]
CanManageForms = Annotated[AccessContext, Depends(require_permission(permissions.FORMS_MANAGE))]


def listed[ItemT: BaseModel](page: Page[Any], items: list[ItemT]) -> ListResponse[ItemT]:
    """A list response of items already built from the page's records."""
    info = PageInfo(
        limit=page.limit, next_cursor=page.next_cursor, has_more=page.has_more, total=page.total
    )
    return ListResponse[ItemT](items=items, page=info)
