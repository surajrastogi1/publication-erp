from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalog import Book, Publication
from app.models.distributor import Distributor, DistributorPricing, PublicationPricing
from app.schemas.pricing import (
    DistributorPricingUpsert,
    PublicationPricingUpsert,
    QuoteItemBreakdown,
    QuoteRequest,
    QuoteResponse,
)

TWO_PLACES = Decimal("0.01")
HUNDRED = Decimal("100.00")


def _round_money(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def set_publication_pricing(
    db: Session, payload: PublicationPricingUpsert
) -> PublicationPricing:
    if not db.get(Publication, payload.publication_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Publication with id {payload.publication_id} not found.",
        )

    stmt = select(PublicationPricing).where(
        PublicationPricing.publication_id == payload.publication_id
    )
    existing = db.scalar(stmt)
    if existing:
        existing.discount_percent = payload.discount_percent
        db.commit()
        db.refresh(existing)
        return existing

    record = PublicationPricing(**payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_publication_pricings(db: Session) -> list[PublicationPricing]:
    return list(db.scalars(select(PublicationPricing)).all())


def set_distributor_pricing(
    db: Session, payload: DistributorPricingUpsert
) -> DistributorPricing:
    if not db.get(Distributor, payload.distributor_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Distributor with id {payload.distributor_id} not found.",
        )
    if not db.get(Publication, payload.publication_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Publication with id {payload.publication_id} not found.",
        )

    stmt = select(DistributorPricing).where(
        DistributorPricing.distributor_id == payload.distributor_id,
        DistributorPricing.publication_id == payload.publication_id,
    )
    existing = db.scalar(stmt)
    if existing:
        existing.discount_percent = payload.discount_percent
        db.commit()
        db.refresh(existing)
        return existing

    record = DistributorPricing(**payload.model_dump())
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def list_distributor_pricings(
    db: Session, distributor_id: int | None = None
) -> list[DistributorPricing]:
    stmt = select(DistributorPricing)
    if distributor_id is not None:
        stmt = stmt.where(DistributorPricing.distributor_id == distributor_id)
    return list(db.scalars(stmt).all())


def calculate_quote(db: Session, payload: QuoteRequest) -> QuoteResponse:
    if not db.get(Distributor, payload.distributor_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Distributor with id {payload.distributor_id} not found.",
        )

    breakdowns: list[QuoteItemBreakdown] = []
    total_qty = 0
    total_gross = Decimal("0.00")
    total_dist_discount = Decimal("0.00")
    total_net = Decimal("0.00")
    total_commission = Decimal("0.00")

    for item in payload.items:
        book = db.get(Book, item.book_id)
        if not book:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Book with id {item.book_id} not found.",
            )

        # 1. Lookup publication purchase discount (defaults to 0% if not configured yet)
        pub_pricing = db.scalar(
            select(PublicationPricing).where(
                PublicationPricing.publication_id == book.publication_id
            )
        )
        pub_disc = pub_pricing.discount_percent if pub_pricing else Decimal("0.00")

        # 2. Lookup distributor discount (or use manual override)
        if item.override_discount_percent is not None:
            dist_disc = item.override_discount_percent
        else:
            dist_pricing = db.scalar(
                select(DistributorPricing).where(
                    DistributorPricing.distributor_id == payload.distributor_id,
                    DistributorPricing.publication_id == book.publication_id,
                )
            )
            if not dist_pricing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"No discount configured for distributor {payload.distributor_id} "
                        f"on publication {book.publication_id} ('{book.title}')."
                    ),
                )
            dist_disc = dist_pricing.discount_percent

        # 3. Exact Rupee/Paise Calculations
        gross = _round_money(book.mrp * item.quantity)
        dist_disc_amt = _round_money(gross * dist_disc / HUNDRED)
        line_total = _round_money(gross - dist_disc_amt)
        net_rate = _round_money(book.mrp * (HUNDRED - dist_disc) / HUNDRED)

        commission_pct = pub_disc - dist_disc
        commission_amt = _round_money(gross * commission_pct / HUNDRED)

        breakdowns.append(
            QuoteItemBreakdown(
                book_id=book.id,
                book_title=book.title,
                publication_id=book.publication_id,
                quantity=item.quantity,
                mrp=book.mrp,
                gross_amount=gross,
                publication_discount_percent=pub_disc,
                distributor_discount_percent=dist_disc,
                distributor_discount_amount=dist_disc_amt,
                net_rate=net_rate,
                line_total=line_total,
                your_commission_percent=commission_pct,
                your_commission_amount=commission_amt,
            )
        )

        total_qty += item.quantity
        total_gross += gross
        total_dist_discount += dist_disc_amt
        total_net += line_total
        total_commission += commission_amt

    return QuoteResponse(
        distributor_id=payload.distributor_id,
        total_quantity=total_qty,
        gross_amount=_round_money(total_gross),
        total_distributor_discount=_round_money(total_dist_discount),
        net_amount=_round_money(total_net),
        total_your_commission=_round_money(total_commission),
        items=breakdowns,
    )