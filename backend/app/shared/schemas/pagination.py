"""The list response shape (API_CONVENTIONS §4): {"items": [...], "page": {...}}."""

from typing import Any, Self

from pydantic import BaseModel, Field

from app.shared.services.query.pagination import Page


class PageInfo(BaseModel):
    limit: int
    next_cursor: str | None
    has_more: bool
    # Only when the client asked for it with include_total=true. `exclude_if` keeps the schema
    # typed in OpenAPI, where a wrapping serializer would make it an untyped object.
    total: int | None = Field(default=None, exclude_if=lambda total: total is None)

    @classmethod
    def of(cls, page: Page[Any]) -> Self:
        return cls(
            limit=page.limit,
            next_cursor=page.next_cursor,
            has_more=page.has_more,
            total=page.total,
        )


class ListResponse[ItemT: BaseModel](BaseModel):
    items: list[ItemT]
    page: PageInfo

    @classmethod
    def from_page(cls, page: Page[Any], item_schema: type[ItemT]) -> Self:
        return cls(
            items=[item_schema.model_validate(item) for item in page.items],
            page=PageInfo.of(page),
        )


def listed[ItemT: BaseModel](page: Page[Any], items: list[ItemT]) -> ListResponse[ItemT]:
    """A list response of items a module already built from the page's records."""
    return ListResponse[ItemT](items=items, page=PageInfo.of(page))
