"""The module's routers, in the order they are mounted under /api/v1."""

from app.modules.documents.routers import (
    actions,
    categories,
    documents,
    files,
    folders,
    retention_policies,
    versions,
)

ROUTERS = (
    files.router,
    folders.router,
    categories.router,
    retention_policies.router,
    documents.router,
    versions.router,
    actions.router,
)
