"""Trees of records, such as departments, cost centers, and accounts.

Each record stores its materialized path, the ids from the root down to itself: `/<id>/…/<id>/`.
A subtree is then every path with its root's path as a prefix. Moving a record rewrites the paths
of its whole subtree, in the transaction that changes its parent.
"""

import uuid
from typing import Any, Protocol

from sqlalchemy import func, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.shared.models.tenant import TenantMixin


class TreeNode(Protocol):
    @property
    def path(self) -> str: ...


def path_under(parent: TreeNode | None, record_id: uuid.UUID) -> str:
    """The path of a record placed under `parent`, or at the top."""
    return f"{parent.path if parent else '/'}{record_id}/"


def is_within(node: TreeNode, ancestor: TreeNode) -> bool:
    """Whether `node` is `ancestor` itself, or somewhere under it."""
    return node.path.startswith(ancestor.path)


async def move_subtree(
    session: AsyncSession,
    model: type[TenantMixin],
    organization_id: uuid.UUID,
    old_path: str,
    new_path: str,
) -> None:
    """Rewrites the path of every record under the one that moved; the caller changes its own.

    Paths hold only ids and slashes, so the LIKE prefix has no wildcard characters.
    """
    columns: Any = model
    statement = (
        update(model)
        .where(
            columns.organization_id == organization_id,
            columns.path.like(f"{old_path}%"),
            columns.path != old_path,
        )
        .values(path=new_path + func.substr(columns.path, len(old_path) + 1))
        .execution_options(synchronize_session=False)
    )
    await session.execute(statement)
