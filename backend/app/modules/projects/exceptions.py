"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError


class ProjectError(StrEnum):
    # A contract is carried out by one project (Q-025).
    CONTRACT_HAS_PROJECT = "projects.contract_has_project"
    # Closed or cancelled.
    PROJECT_OVER = "projects.project_over"
    # Only one in planning, without documents or a budget that was sent, is deleted.
    PROJECT_KEPT = "projects.project_kept"
    ALREADY_MEMBER = "projects.already_member"
    TEAM_FULL = "projects.team_full"
    # Unfinished tasks are given to somebody else first.
    MEMBER_HAS_TASKS = "projects.member_has_tasks"
    # As many parts, tasks, or milestones as a project can have.
    PLAN_FULL = "projects.plan_full"
    WBS_TOO_DEEP = "projects.wbs_too_deep"
    # Work starts when the project does.
    PROJECT_NOT_ACTIVE = "projects.project_not_active"
    # Done or cancelled.
    TASK_FINISHED = "projects.task_finished"
    # What it depends on isn't finished.
    TASK_WAITS = "projects.task_waits"
    # Tasks would wait for each other.
    TASK_LOOP = "projects.task_loop"
    SUBTASKS_OPEN = "projects.subtasks_open"
    # It was started, or others belong to it or depend on it.
    TASK_KEPT = "projects.task_kept"
    MILESTONE_REACHED = "projects.milestone_reached"
    # Another revision is being prepared or reviewed.
    BUDGET_IN_PREPARATION = "projects.budget_in_preparation"
    # In review, or decided.
    BUDGET_LOCKED = "projects.budget_locked"
    # The organization has no request type for budgets.
    BUDGET_APPROVAL_UNAVAILABLE = "projects.budget_approval_unavailable"


def project_error(code: ProjectError) -> AppError:
    return AppError(code, status_code=409)
