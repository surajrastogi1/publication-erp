from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.invoice import InvoiceCreate, InvoiceRead, InvoiceUpdate
from app.services import invoice_service

router = APIRouter(prefix="/invoices", tags=["Invoices & Editor"])


@router.post("", response_model=InvoiceRead, status_code=status.HTTP_201_CREATED)
def create_invoice(payload: InvoiceCreate, db: Session = Depends(get_db)):
    return invoice_service.create_invoice(db, payload)


@router.get("", response_model=list[InvoiceRead])
def list_invoices(
    distributor_id: int | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return invoice_service.list_invoices(
        db,
        distributor_id=distributor_id,
        status_filter=status_filter,
        skip=skip,
        limit=limit,
    )


@router.get("/{invoice_id}", response_model=InvoiceRead)
def get_invoice(invoice_id: int, db: Session = Depends(get_db)):
    return invoice_service.get_invoice(db, invoice_id)


@router.put("/{invoice_id}", response_model=InvoiceRead)
def update_invoice(
    invoice_id: int, payload: InvoiceUpdate, db: Session = Depends(get_db)
):
    return invoice_service.update_invoice(db, invoice_id, payload)