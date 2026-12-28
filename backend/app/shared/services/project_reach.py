"""Which projects somebody works on, for the `project` data scope (PERMISSIONS §3, D-135).

`projects` registers the query (`ModuleRegistry.project_reach`), and `access` asks it when it
resolves a grant at the `project` scope. Without it, such a grant reaches nothing. It also says
whether a role can be assigned over a project (`ModuleRegistry.project_standing`, D-139).
"""

import uuid
from collections.abc import Awaitable, Callable

from sqlalchemy.ext.asyncio import AsyncSession

# (session, organization id, user id) -> the projects they manage or are a member of.
type ProjectReach = Callable[[AsyncSession, uuid.UUID, uuid.UUID], Awaitable[frozenset[uuid.UUID]]]

# (session, organization id, project id) -> whether it still goes on; None if there is none.
type ProjectStanding = Callable[[AsyncSession, uuid.UUID, uuid.UUID], Awaitable[bool | None]]
