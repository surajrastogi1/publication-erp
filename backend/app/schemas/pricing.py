from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PublicationPricingUpsert(BaseModel):
    publication_id: int
    discount_percent: Decimal = Field(..., ge=0, le=100, max_digits=5, decimal_places=2)


class PublicationPricingRead(PublicationPricingUpsert):
    id: int
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DistributorPricingUpsert(BaseModel):
    distributor_id: int
    publication_id: int
    discount_percent: Decimal = Field(..., ge=0, le=100, max_digits=5, decimal_places=2)


class DistributorPricingRead(DistributorPricingUpsert):
    id: int
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class QuoteItemInput(BaseModel):
    book_id: int
    quantity: int = Field(..., gt=0)
    # Optional manual override if a specific bill uses a custom discount
    override_discount_percent: Decimal | None = Field(
        default=None, ge=0, le=100, max_digits=5, decimal_places=2
    )


class QuoteRequest(BaseModel):
    distributor_id: int
    items: list[QuoteItemInput] = Field(..., min_length=1)


class QuoteItemBreakdown(BaseModel):
    book_id: int
    book_title: str
    publication_id: int
    quantity: int
    mrp: Decimal
    gross_amount: Decimal
    publication_discount_percent: Decimal
    distributor_discount_percent: Decimal
    distributor_discount_amount: Decimal
    net_rate: Decimal
    line_total: Decimal
    your_commission_percent: Decimal
    your_commission_amount: Decimal


class QuoteResponse(BaseModel):
    distributor_id: int
    total_quantity: int
    gross_amount: Decimal
    total_distributor_discount: Decimal
    net_amount: Decimal
    total_your_commission: Decimal
    items: list[QuoteItemBreakdown]
    