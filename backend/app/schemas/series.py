from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SeriesBase(BaseModel):
    publication_id: int
    name: str = Field(..., min_length=1, max_length=255)
    subject: str | None = Field(default=None, max_length=100)


class SeriesCreate(SeriesBase):
    pass


class SeriesUpdate(BaseModel):
    publication_id: int | None = None
    name: str | None = Field(default=None, min_length=1, max_length=255)
    subject: str | None = Field(default=None, max_length=100)


class SeriesRead(SeriesBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)