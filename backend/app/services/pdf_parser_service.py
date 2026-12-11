import io
import re
from decimal import Decimal, InvalidOperation

import pdfplumber
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.catalog import Book
from app.models.distributor import Distributor
from app.schemas.pdf_parser import ParsedInvoiceResponse, ParsedLineItem


def _to_decimal(value: str | None) -> Decimal | None:
    if not value:
        return None
    cleaned = re.sub(r"[^\d.]", "", value.strip())
    if not cleaned:
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _to_int(value: str | None) -> int | None:
    if not value:
        return None
    cleaned = re.sub(r"[^\d]", "", value.strip())
    return int(cleaned) if cleaned else None


def _extract_header_fields(text: str) -> tuple[str | None, str | None, str | None]:
    # 1. Invoice / Bill Number (e.g. "Bill No. CS-822")
    inv_match = re.search(
        r"(?:Invoice|Bill)\s*(?:No\.?|Number|#)\s*[:\-]?\s*([A-Za-z0-9\/\-]+)",
        text,
        re.IGNORECASE,
    )
    invoice_number = inv_match.group(1).strip() if inv_match else None

    # 2. Invoice Date (supports "Dt. 29/07/2026", "Date:", "Dated:")
    date_match = re.search(
        r"(?:Dated?|Dt\.?)\s*[:\-]?\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4}|\d{1,2}[\-\s][A-Za-z]{3,9}[\-\s]\d{2,4})",
        text,
        re.IGNORECASE,
    )
    invoice_date = date_match.group(1).strip() if date_match else None

    # 3. Customer / Party Name: check "Book To" first, then "M/s" or "To,"
    customer_name = None
    book_to_match = re.search(
        r"Book\s*To\s*[:\-]?\s*([^\n\r]+)",
        text,
        re.IGNORECASE,
    )
    if book_to_match:
        customer_name = book_to_match.group(1).strip(" ,:-")
    else:
        cust_match = re.search(
            r"(?:To\s*,|M\/s\.?|Bill\s*To|Customer\s*Name|Party\s*Name)\s*[:\-]?\s*([^\n\r]+)",
            text,
            re.IGNORECASE,
        )
        if cust_match:
            raw_cust = cust_match.group(1).strip()
            raw_cust = re.split(r"\bShip\s*To\b", raw_cust, flags=re.IGNORECASE)[0]
            customer_name = raw_cust.strip(" ,:-")

    return invoice_number, invoice_date, customer_name


def _match_distributor(db: Session, customer_name: str | None) -> Distributor | None:
    if not customer_name:
        return None
    # Try matching the primary name before the first comma (e.g. "PUNIT RASTOGI")
    primary_part = customer_name.split(",")[0]
    clean_name = re.sub(r"[^A-Za-z0-9\s]", "", primary_part).strip()
    if len(clean_name) < 3:
        return None
    stmt = select(Distributor).where(
        Distributor.is_active.is_(True),
        Distributor.name.ilike(f"%{clean_name[:25]}%"),
    )
    return db.scalar(stmt)


def _match_book(db: Session, raw_title: str) -> Book | None:
    clean_title = raw_title.strip()
    if len(clean_title) < 3:
        return None
    stmt = select(Book).where(
        Book.is_active.is_(True),
        Book.title.ilike(f"%{clean_title}%"),
    )
    return db.scalar(stmt)


def _parse_table_rows(db: Session, tables: list[list[list[str | None]]]) -> list[ParsedLineItem]:
    items: list[ParsedLineItem] = []

    for table in tables:
        if not table or len(table) < 2:
            continue

        header = [str(cell or "").lower().strip() for cell in table[0]]
        title_idx = next((i for i, h in enumerate(header) if any(k in h for k in ("particular", "book", "title", "description", "item"))), None)
        qty_idx = next((i for i, h in enumerate(header) if any(k in h for k in ("qty", "quantity", "pcs", "copies"))), None)
        mrp_idx = next((i for i, h in enumerate(header) if any(k in h for k in ("mrp", "rate", "price"))), None)
        disc_idx = next((i for i, h in enumerate(header) if "disc" in h or "%" in h), None)
        amt_idx = next((i for i, h in enumerate(header) if any(k in h for k in ("amount", "total", "net"))), None)

        if title_idx is None or qty_idx is None or mrp_idx is None:
            continue

        for row in table[1:]:
            if len(row) <= max(title_idx, qty_idx, mrp_idx):
                continue

            raw_title = (row[title_idx] or "").replace("\n", " ").strip()
            qty = _to_int(row[qty_idx])
            mrp = _to_decimal(row[mrp_idx])

            if not raw_title or not qty or not mrp or "total" in raw_title.lower():
                continue

            disc = _to_decimal(row[disc_idx]) if disc_idx is not None and len(row) > disc_idx else None
            amt = _to_decimal(row[amt_idx]) if amt_idx is not None and len(row) > amt_idx else None
            matched_book = _match_book(db, raw_title)

            items.append(
                ParsedLineItem(
                    raw_title=raw_title,
                    matched_book_id=matched_book.id if matched_book else None,
                    matched_book_title=matched_book.title if matched_book else None,
                    quantity=qty,
                    mrp=mrp,
                    extracted_discount_percent=disc,
                    extracted_amount=amt,
                )
            )

    return items


def _parse_text_lines(db: Session, text: str) -> list[ParsedLineItem]:
    """Fallback parser for borderless PDF bills like Little Champs Publications."""
    items: list[ParsedLineItem] = []

    # Check if bill has a group/footer discount like "Discount @ 80.00 %"
    disc_match = re.search(r"Discount\s*@\s*(\d+(?:\.\d+)?)\s*%", text, re.IGNORECASE)
    bill_discount = Decimal(disc_match.group(1)) if disc_match else None

    # Match lines shaped like: "<BOOK TITLE> <QTY> <RATE> <AMOUNT>"
    # Example: "UKG KIT 5 1700.00 8500.00"
    line_pattern = re.compile(
        r"^(?P<title>[A-Za-z0-9\s\-\.\(\)\/&]+?)\s+(?P<qty>\d+)\s+(?P<rate>\d+\.\d{2})\s+(?P<amount>\d+\.\d{2})$"
    )

    ignore_prefixes = (
        "total",
        "postage",
        "packing",
        "net amount",
        "group",
        "hsn",
        "item description",
        "bill of supply",
    )

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.lower().startswith(ignore_prefixes):
            continue

        match = line_pattern.match(line)
        if not match:
            continue

        raw_title = match.group("title").strip()
        # Strip leading serial number if present (e.g. "1 UKG KIT" -> "UKG KIT")
        raw_title = re.sub(r"^\d+\s+", "", raw_title).strip()
        if not raw_title or raw_title.lower().startswith(ignore_prefixes):
            continue

        qty = int(match.group("qty"))
        mrp = Decimal(match.group("rate"))
        amt = Decimal(match.group("amount"))
        matched_book = _match_book(db, raw_title)

        items.append(
            ParsedLineItem(
                raw_title=raw_title,
                matched_book_id=matched_book.id if matched_book else None,
                matched_book_title=matched_book.title if matched_book else None,
                quantity=qty,
                mrp=mrp,
                extracted_discount_percent=bill_discount,
                extracted_amount=amt,
            )
        )

    return items


def parse_publication_bill_pdf(
    db: Session, filename: str, file_bytes: bytes
) -> ParsedInvoiceResponse:
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported.",
        )

    full_text_parts: list[str] = []
    all_tables: list[list[list[str | None]]] = []

    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                full_text_parts.append(page_text)
                page_tables = page.extract_tables() or []
                all_tables.extend(page_tables)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Could not read PDF file: {exc}",
        )

    full_text = "\n".join(full_text_parts)
    if not full_text.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No selectable text found in PDF (it may be a scanned image PDF).",
        )

    invoice_number, invoice_date, customer_name = _extract_header_fields(full_text)
    matched_dist = _match_distributor(db, customer_name)

    # Try bordered tables first; fall back to borderless text-line extraction
    items = _parse_table_rows(db, all_tables)
    if not items:
        items = _parse_text_lines(db, full_text)

    return ParsedInvoiceResponse(
        filename=filename,
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        customer_name=customer_name,
        matched_distributor_id=matched_dist.id if matched_dist else None,
        matched_distributor_name=matched_dist.name if matched_dist else None,
        items=items,
        raw_text_preview=full_text[:1000],
    )