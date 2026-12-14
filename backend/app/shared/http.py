"""Response helpers shared by every module's routers (API_CONVENTIONS §3)."""

from typing import Any

from fastapi import Request, Response


def set_location(request: Request, response: Response, route_name: str, **params: Any) -> None:
    """The `Location` header of a `201 Created` response: the URL of the new record."""
    path = request.app.url_path_for(route_name, **{k: str(v) for k, v in params.items()})
    response.headers["Location"] = str(path)
