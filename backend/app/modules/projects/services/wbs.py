"""The work breakdown structure of a project (D-136).

A project has few enough parts to read them all, so moves are checked in memory. Changes wait for
each other on the project's row.
"""

import uuid
from collections import defaultdict
from collections.abc import Sequence

from app.core.exceptions import AppError, ErrorCode
from app.modules.projects import permissions
from app.modules.projects.exceptions import ProjectError, project_error
from app.modules.projects.models import Project, ProjectTask, WbsElement
from app.modules.projects.models.planning import MAX_DEPTH, MAX_ELEMENTS
from app.modules.projects.schemas.wbs import (
    WbsElementCreate,
    WbsElementRead,
    WbsElementUpdate,
    WorkBreakdown,
)
from app.modules.projects.services.access import ProjectDesk, check_not_over
from app.modules.projects.services.checks import invalid
from app.shared.repositories.records import RecordRepository
from app.shared.services.records import found
from app.shared.services.versioning import ensure_version


class Tree:
    """The parts of one project, by their parent, in order."""

    def __init__(self, elements: Sequence[WbsElement]) -> None:
        self.by_id = {each.id: each for each in elements}
        self.under: dict[uuid.UUID | None, list[WbsElement]] = defaultdict(list)
        for each in sorted(elements, key=lambda each: (each.position, each.id)):
            self.under[each.parent_id].append(each)

    def depth(self, element_id: uuid.UUID | None) -> int:
        """1 at the top; 0 for no element."""
        return 0 if element_id is None else 1 + self.depth(self.by_id[element_id].parent_id)

    def height(self, element: WbsElement) -> int:
        """1 without parts of its own."""
        return 1 + max((self.height(each) for each in self.under[element.id]), default=0)

    def holds(self, element: WbsElement, other_id: uuid.UUID | None) -> bool:
        """Whether the other is the element itself, or somewhere under it."""
        while other_id is not None:
            if other_id == element.id:
                return True
            other_id = self.by_id[other_id].parent_id
        return False

    def place(self, element: WbsElement, parent_id: uuid.UUID | None, position: int | None) -> None:
        """Puts it under the parent, last or at the position, and numbers those around it."""
        old = self.under[element.parent_id]
        if element in old:
            old.remove(element)
        new = self.under[parent_id]
        new.insert(len(new) if position is None else position - 1, element)
        element.parent_id = parent_id
        self._number(old)
        self._number(new)

    def drop(self, element: WbsElement) -> None:
        self.under[element.parent_id].remove(element)
        self._number(self.under[element.parent_id])

    def read(self, parent_id: uuid.UUID | None = None, prefix: str = "") -> list[WbsElementRead]:
        items: list[WbsElementRead] = []
        for number, each in enumerate(self.under[parent_id], start=1):
            code = f"{prefix}{number}"
            items.append(
                WbsElementRead(
                    id=each.id,
                    code=code,
                    name=each.name,
                    parent_id=each.parent_id,
                    position=number,
                    version=each.version,
                )
            )
            items += self.read(each.id, f"{code}.")
        return items

    @staticmethod
    def _number(siblings: list[WbsElement]) -> None:
        for position, each in enumerate(siblings, start=1):
            if each.position != position:
                each.position = position


class WbsService:
    def __init__(self, desk: ProjectDesk) -> None:
        self.desk = desk
        self.session = desk.session
        self.elements = RecordRepository(desk.session, WbsElement, desk.organization_id)

    async def read(self, project_id: uuid.UUID) -> WorkBreakdown:
        project = await self.desk.to_read(project_id)
        return WorkBreakdown(items=(await self._tree(project)).read())

    async def add(self, project_id: uuid.UUID, payload: WbsElementCreate) -> WorkBreakdown:
        project, tree = await self._changing(project_id)
        if len(tree.by_id) >= MAX_ELEMENTS:
            raise project_error(ProjectError.PLAN_FULL)
        self._check_parent(tree, payload.parent_id, height=1)
        element = WbsElement(
            id=uuid.uuid7(),
            organization_id=self.desk.organization_id,
            project_id=project.id,
            parent_id=payload.parent_id,
            position=1,
            name=payload.name,
        )
        tree.place(element, payload.parent_id, payload.position)
        self.session.add(element)
        return await self._committed(project)

    async def update(
        self, project_id: uuid.UUID, element_id: uuid.UUID, payload: WbsElementUpdate
    ) -> WorkBreakdown:
        project, tree = await self._changing(project_id)
        element = found(tree.by_id.get(element_id))
        ensure_version(element.version, payload.version)
        changes = payload.changes()
        element.name = changes.get("name", element.name)
        parent_id = changes.get("parent_id", element.parent_id)
        moved = parent_id != element.parent_id
        if moved:
            self._check_parent(tree, parent_id, height=tree.height(element))
            if tree.holds(element, parent_id):
                raise invalid("parent_id")
        if moved or "position" in changes:
            tree.place(element, parent_id, changes.get("position"))
        return await self._committed(project)

    async def remove(self, project_id: uuid.UUID, element_id: uuid.UUID) -> WorkBreakdown:
        """One with neither parts nor tasks: `409 record_in_use` otherwise."""
        project, tree = await self._changing(project_id)
        element = found(tree.by_id.get(element_id))
        tasks = RecordRepository(self.session, ProjectTask, self.desk.organization_id)
        if tree.under[element.id] or await tasks.any(ProjectTask.element_id == element.id):
            raise AppError(ErrorCode.RECORD_IN_USE, status_code=409)
        tree.drop(element)
        await self.session.delete(element)
        return await self._committed(project)

    async def _changing(self, project_id: uuid.UUID) -> tuple[Project, Tree]:
        project = await self.desk.to_change(project_id, permissions.TASKS_MANAGE)
        check_not_over(project)
        return project, await self._tree(project)

    async def _tree(self, project: Project) -> Tree:
        return Tree(await self.elements.all(WbsElement.project_id == project.id))

    async def _committed(self, project: Project) -> WorkBreakdown:
        await self.session.commit()
        return WorkBreakdown(items=(await self._tree(project)).read())

    @staticmethod
    def _check_parent(tree: Tree, parent_id: uuid.UUID | None, height: int) -> None:
        if parent_id is not None and parent_id not in tree.by_id:
            raise invalid("parent_id")
        if tree.depth(parent_id) + height > MAX_DEPTH:
            raise project_error(ProjectError.WBS_TOO_DEEP)
