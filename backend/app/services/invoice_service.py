from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models.catalog import Book
from app.models.distributor import Distributor, DistributorPricing
from app.models.invoice import Invoice, InvoiceItem
from app.schemas.invoice import InvoiceCreate, InvoiceItemInput, InvoiceUpdate

TWO_PLACES = Decimal("0.01")
HUNDRED = Decimal("100.00")


def _round_money(value: Decimal) -> Decimal:
    return value.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def _build_invoice_items(
    db: Session, distributor_id: int, raw_items: list[InvoiceItemInput]
) -> tuple[list[InvoiceItem], Decimal, Decimal, Decimal]:
    built_items: list[InvoiceItem] = []
    gross_total = Decimal("0.00")
    discount_total = Decimal("0.00")
    net_total = Decimal("0.00")

    for raw in raw_items:
        book = db.get(Book, raw.book_id)
        if not book:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Book with id {raw.book_id} not found.",
            )

        if raw.discount_percent is not None:
            disc_pct = raw.discount_percent
        else:
            dist_pricing = db.scalar(
                select(DistributorPricing).where(
                    DistributorPricing.distributor_id == distributor_id,
                    DistributorPricing.publication_id == book.publication_id,
                )
            )
            if not dist_pricing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"No discount configured for distributor {distributor_id} "
                        f"on publication {book.publication_id} ('{book.title}'). "
                        "Configure distributor pricing first or pass discount_percent explicitly."
                    ),
                )
            disc_pct = dist_pricing.discount_percent

        line_gross = _round_money(book.mrp * raw.quantity)
        line_disc = _round_money(line_gross * disc_pct / HUNDRED)
        line_net = _round_money(line_gross - line_disc)
        net_rate = _round_money(book.mrp * (HUNDRED - disc_pct) / HUNDRED)

        built_items.append(
            InvoiceItem(
                book_id=book.id,
                quantity=raw.quantity,
                mrp=book.mrp,
                discount_percent=disc_pct,
                net_rate=net_rate,
                line_total=line_net,
            )
        )

        gross_total += line_gross
        discount_total += line_disc
        net_total += line_net

    return (
        built_items,
        _round_money(gross_total),
        _round_money(discount_total),
        _round_money(net_total),
    )


def create_invoice(db: Session, payload: InvoiceCreate) -> Invoice:
    if not db.get(Distributor, payload.distributor_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Distributor with id {payload.distributor_id} not found.",
        )

    items, gross_amt, disc_amt, net_amt = _build_invoice_items(
        db, payload.distributor_id, payload.items
    )

    invoice = Invoice(
        invoice_number=payload.invoice_number,
        distributor_id=payload.distributor_id,
        invoice_date=payload.invoice_date,
        gross_amount=gross_amt,
        discount_amount=disc_amt,
        net_amount=net_amt,
        status=payload.status,
        notes=payload.notes,
        source_pdf_name=payload.source_pdf_name,
        items=items,
    )
    db.add(invoice)
    try:
        db.commit()
        db.refresh(invoice)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Invoice number '{payload.invoice_number}' already exists.",
        )
    return get_invoice(db, invoice.id)


def get_invoice(db: Session, invoice_id: int) -> Invoice:
    stmt = (
        select(Invoice)
        .options(selectinload(Invoice.items))
        .where(Invoice.id == invoice_id)
    )
    invoice = db.scalar(stmt)
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Invoice with id {invoice_id} not found.",
        )
    return invoice


def list_invoices(
    db: Session,
    distributor_id: int | None = None,
    status_filter: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Invoice]:
    stmt = select(Invoice).options(selectinload(Invoice.items))
    if distributor_id is not None:
        stmt = stmt.where(Invoice.distributor_id == distributor_id)
    if status_filter:
        stmt = stmt.where(Invoice.status == status_filter)
    stmt = stmt.order_by(Invoice.invoice_date.desc(), Invoice.id.desc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def update_invoice(
    db: Session, invoice_id: int, payload: InvoiceUpdate
) -> Invoice:
    invoice = get_invoice(db, invoice_id)
    update_data = payload.model_dump(exclude_unset=True)

    target_distributor_id = update_data.get("distributor_id", invoice.distributor_id)
    if "distributor_id" in update_data and not db.get(Distributor, target_distributor_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Distributor with id {target_distributor_id} not found.",
        )

    # Update header fields
    for field in ("invoice_number", "distributor_id", "invoice_date", "status", "notes"):
        if field in update_data:
            setattr(invoice, field, update_data[field])

    # If line items were edited, rebuild and recalculate totals
    if "items" in update_data and update_data["items"] is not None:
        new_items, gross_amt, disc_amt, net_amt = _build_invoice_items(
            db, target_distributor_id, payload.items
        )
        invoice.items.clear()
        invoice.items.extend(new_items)
        invoice.gross_amount = gross_amt
        invoice.discount_amount = disc_amt
        invoice.net_amount = net_amt

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another invoice with that invoice number already exists.",
        )
    return get_invoice(db, invoice.id)