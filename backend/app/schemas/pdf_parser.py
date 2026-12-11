from decimal import Decimal

from pydantic import BaseModel


class ParsedLineItem(BaseModel):
    raw_title: str
    matched_book_id: int | None = None
    matched_book_title: str | None = None
    quantity: int
    mrp: Decimal
    extracted_discount_percent: Decimal | None = None
    extracted_amount: Decimal | None = None


class ParsedInvoiceResponse(BaseModel):
    filename: str
    invoice_number: str | None = None
    invoice_date: str | None = None
    customer_name: str | None = None
    matched_distributor_id: int | None = None
    matched_distributor_name: str | None = None
    items: list[ParsedLineItem]
    raw_text_preview: str