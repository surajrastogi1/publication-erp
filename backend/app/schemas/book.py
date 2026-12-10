from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class BookBase(BaseModel):
    publication_id: int
    series_id: int | None = None
    title: str = Field(..., min_length=1, max_length=255)
    class_level: str | None = Field(default=None, max_length=50)
    isbn: str | None = Field(default=None, max_length=50)
    mrp: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2)


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    publication_id: int | None = None
    series_id: int | None = None
    title: str | None = Field(default=None, min_length=1, max_length=255)
    class_level: str | None = Field(default=None, max_length=50)
    isbn: str | None = Field(default=None, max_length=50)
    mrp: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    is_active: bool | None = None


class BookRead(BookBase):
    id: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)