"""What a check of a file to import found (D-112, D-132)."""

from pydantic import Field

from app.shared.schemas.base import ResponseSchema


class ImportIssueBase(ResponseSchema):
    """A module's own narrows `column` to its headings, so that the API names them."""

    line: int | None = Field(
        description="The row of the sheet, where the headings are row 1. Null: the whole file"
    )
    column: str | None = Field(
        description="The heading as the module writes it, or as the file has one it doesn't know"
    )
    code: str = Field(description="A field code, one of `imports.*`, or one of the module's own")
    message: str = Field(description="In the language of the request, for whoever filled it in")
