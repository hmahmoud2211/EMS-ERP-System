"""`sync-permissions`: the catalogue follows the code (DATABASE_SCHEMA §5, D-075).

Run it after every migration. It adds new permissions, refreshes changed descriptions, deprecates
removed ones, and keeps the system role complete. A second run changes nothing.
"""

from app.cli.runtime import Runtime
from app.modules.access.services.sync import SyncReport, sync_permissions


def describe(report: SyncReport) -> str:
    if not (report.added or report.refreshed or report.deprecated):
        return "Permissions are up to date. Nothing changed."
    lines = []
    for label, codes in (
        ("Added", report.added),
        ("Refreshed", report.refreshed),
        ("Deprecated", report.deprecated),
    ):
        if codes:
            lines.append(f"{label} ({len(codes)}): {', '.join(codes)}")
    return "\n".join(lines)


async def sync(runtime: Runtime) -> str:
    return describe(await sync_permissions(runtime.session, runtime.registry.permissions))
