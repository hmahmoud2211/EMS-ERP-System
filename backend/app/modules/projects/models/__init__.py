"""The module's tables (D-135)."""

from app.modules.projects.models.budgets import (
    PROJECT_BUDGET,
    ProjectBudget,
    ProjectBudgetLine,
)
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
    "PROJECT_BUDGET",
    "PROJECT_TASK",
    "Project",
    "ProjectBudget",
    "ProjectBudgetLine",
    "ProjectCategory",
    "ProjectMember",
    "ProjectMilestone",
    "ProjectTask",
    "TaskAssignee",
    "TaskDependency",
    "WbsElement",
]
