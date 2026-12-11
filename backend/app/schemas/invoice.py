from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _reject_swagger_placeholder(value: str | None) -> str | None:
    if value is not None and value.strip().lower() == "string":
        raise ValueError("Replace Swagger's placeholder 'string' with a real value (or omit the field).")
    return value


class InvoiceItemInput(BaseModel):
    book_id: int = Field(..., examples=[1])
    quantity: int = Field(..., gt=0, examples=[5])
    discount_percent: Decimal | None = Field(
        default=None, ge=0, le=100, max_digits=5, decimal_places=2, examples=[70.00]
    )


class InvoiceCreate(BaseModel):
    invoice_number: str = Field(..., min_length=1, max_length=100, examples=["CS-822"])
    distributor_id: int = Field(..., examples=[1])
    invoice_date: date = Field(..., examples=["2026-07-29"])
    status: str = Field(default="draft", pattern="^(draft|finalized|paid)$", examples=["draft"])
    notes: str | None = Field(default=None, examples=[None])
    source_pdf_name: str | None = Field(default=None, examples=["822.pdf"])
    items: list[InvoiceItemInput] = Field(..., min_length=1)

    @field_validator("invoice_number", "notes")
    @classmethod
    def check_not_placeholder(cls, v: str | None) -> str | None:
        return _reject_swagger_placeholder(v)


class InvoiceUpdate(BaseModel):
    invoice_number: str | None = Field(default=None, min_length=1, max_length=100, examples=["CS-822"])
    distributor_id: int | None = Field(default=None, examples=[1])
    invoice_date: date | None = Field(default=None, examples=["2026-07-29"])
    status: str | None = Field(default=None, pattern="^(draft|finalized|paid)$", examples=["finalized"])
    notes: str | None = Field(default=None, examples=[None])
    items: list[InvoiceItemInput] | None = Field(default=None, min_length=1)

    @field_validator("invoice_number", "notes")
    @classmethod
    def check_not_placeholder(cls, v: str | None) -> str | None:
        return _reject_swagger_placeholder(v)


class InvoiceItemRead(BaseModel):
    id: int
    book_id: int
    quantity: int
    mrp: Decimal
    discount_percent: Decimal
    net_rate: Decimal
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)


class InvoiceRead(BaseModel):
    id: int
    invoice_number: str
    distributor_id: int
    invoice_date: date
    gross_amount: Decimal
    discount_amount: Decimal
    net_amount: Decimal
    status: str
    notes: str | None
    source_pdf_name: str | None
    created_at: datetime
    items: list[InvoiceItemRead]

    model_config = ConfigDict(from_attributes=True)