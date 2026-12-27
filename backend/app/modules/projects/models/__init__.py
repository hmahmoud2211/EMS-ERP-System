"""The module's tables (D-135)."""

from app.modules.projects.models.milestones import ProjectMilestone
from app.modules.projects.models.planning import (
    PROJECT_TASK,
    ProjectTask,
    TaskAssignee,
    TaskDependency,
    WbsElement,
)
from app.modules.projects.models.projects import (
    PROJECT,
    Project,
    ProjectCategory,
    ProjectMember,
)

__all__ = [
    "PROJECT",
    "PROJECT_TASK",
    "Project",
    "ProjectCategory",
    "ProjectMember",
    "ProjectMilestone",
    "ProjectTask",
    "TaskAssignee",
    "TaskDependency",
    "WbsElement",
]
