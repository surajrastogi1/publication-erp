from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class DistributorBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    contact_person: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=50)
    email: EmailStr | None = None
    city: str | None = Field(default=None, max_length=100)
    address: str | None = Field(default=None, max_length=500)
    gst_number: str | None = Field(default=None, max_length=50)


class DistributorCreate(DistributorBase):
    pass


class DistributorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    contact_person: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=50)
    email: EmailStr | None = None
    city: str | None = Field(default=None, max_length=100)
    address: str | None = Field(default=None, max_length=500)
    gst_number: str | None = Field(default=None, max_length=50)
    is_active: bool | None = None


class DistributorRead(DistributorBase):
    id: int
    is_active: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)