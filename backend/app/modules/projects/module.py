"""Registers the `projects` module with the kernel (ARCHITECTURE §6.3, D-135)."""

from app.modules.projects.events import EVENT_TYPES
from app.modules.projects.permissions import MODULE_FLAG, MODULE_ID, PERMISSIONS
from app.modules.projects.repositories.usage import USAGE_CHECKS
from app.modules.projects.routers import ROUTERS
from app.modules.projects.services.budget_approval import APPROVABLE_BUDGET
from app.modules.projects.services.categories import set_up_categories
from app.modules.projects.services.documents import link_targets
from app.modules.projects.services.notices import NOTIFICATION_TYPES
from app.modules.projects.services.numbers import DOCUMENT_TYPES
from app.modules.projects.services.reach import project_goes_on, projects_of
from app.modules.projects.services.resolvers import PROJECT_MANAGER
from app.modules.projects.services.search import SOURCES
from app.shared.registries import ModuleRegistry


def register(registry: ModuleRegistry) -> None:
    registry.add_permissions(MODULE_ID, *PERMISSIONS)
    registry.add_feature_flags(MODULE_ID, MODULE_FLAG)
    for document_type in DOCUMENT_TYPES:
        registry.numbering.add(MODULE_ID, document_type)
    registry.events.add_types(MODULE_ID, *EVENT_TYPES)
    registry.add_notification_types(MODULE_ID, *NOTIFICATION_TYPES)
    registry.approvals.add_types(MODULE_ID, APPROVABLE_BUDGET)
    registry.approvals.add_resolvers(MODULE_ID, PROJECT_MANAGER)
    registry.search.add_sources(MODULE_ID, *SOURCES)
    registry.set_project_reach(projects_of, project_goes_on)
    registry.add_organization_setup(set_up_categories)
    registry.document_links.add_targets(MODULE_ID, *link_targets(registry))
    for target, check in USAGE_CHECKS.items():
        registry.add_usage_check(target, check)
    for router in ROUTERS:
        registry.add_router(router)
