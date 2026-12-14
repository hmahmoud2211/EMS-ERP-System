"""The list response shape (API_CONVENTIONS §4): {"items": [...], "page": {...}}."""

from typing import Any, Self

from pydantic import BaseModel, SerializationInfo, SerializerFunctionWrapHandler, model_serializer

from app.shared.services.query.pagination import Page


class PageInfo(BaseModel):
    limit: int
    next_cursor: str | None
    has_more: bool
    total: int | None = None

    @model_serializer(mode="wrap")
    def _omit_absent_total(
        self, handler: SerializerFunctionWrapHandler, _: SerializationInfo
    ) -> dict[str, Any]:
        """`total` appears only when the client asked for it with include_total=true."""
        data: dict[str, Any] = handler(self)
        if self.total is None:
            data.pop("total", None)
        return data


class ListResponse[ItemT: BaseModel](BaseModel):
    items: list[ItemT]
    page: PageInfo

    @classmethod
    def from_page(cls, page: Page[Any], item_schema: type[ItemT]) -> Self:
        return cls(
            items=[item_schema.model_validate(item) for item in page.items],
            page=PageInfo(
                limit=page.limit,
                next_cursor=page.next_cursor,
                has_more=page.has_more,
                total=page.total,
            ),
        )
