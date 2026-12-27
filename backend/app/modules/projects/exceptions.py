"""Module error codes (API_CONVENTIONS §7), translated in `locales/<locale>.json`."""

from enum import StrEnum

from app.core.exceptions import AppError


class ProjectError(StrEnum):
    # A contract is carried out by one project (Q-025).
    CONTRACT_HAS_PROJECT = "projects.contract_has_project"
    # Closed or cancelled.
    PROJECT_OVER = "projects.project_over"
    # Only one in planning, and without documents, is deleted.
    PROJECT_KEPT = "projects.project_kept"
    ALREADY_MEMBER = "projects.already_member"
    TEAM_FULL = "projects.team_full"


def project_error(code: ProjectError) -> AppError:
    return AppError(code, status_code=409)
