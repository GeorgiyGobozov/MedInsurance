"""Shared response schemas."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class MessageResponse(BaseModel):
    """Simple textual response."""

    detail: str


class Page(BaseModel, Generic[T]):
    """Paginated collection response."""

    items: list[T] = Field(description="Page items")
    total: int = Field(ge=0, description="Total number of matching records")
    page: int = Field(ge=1, description="1-based page number")
    size: int = Field(ge=1, le=200, description="Page size")
    pages: int = Field(ge=0, description="Total number of pages")

    @classmethod
    def build(cls, items: list[T], total: int, page: int, size: int) -> "Page[T]":
        """Create a page, deriving the page count from ``total`` and ``size``.

        Args:
            items: Items of the current page.
            total: Total number of matching records.
            page: 1-based page number.
            size: Page size.

        Returns:
            Populated page model.
        """
        pages = (total + size - 1) // size if total else 0
        return cls(items=items, total=total, page=page, size=size, pages=pages)
