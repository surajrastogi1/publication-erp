from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.pdf_parser import ParsedInvoiceResponse
from app.services import pdf_parser_service

router = APIRouter(prefix="/pdf", tags=["PDF Processing"])


@router.post("/parse-bill", response_model=ParsedInvoiceResponse)
async def parse_bill_pdf(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    file_bytes = await file.read()
    return pdf_parser_service.parse_publication_bill_pdf(
        db=db,
        filename=file.filename or "uploaded_bill.pdf",
        file_bytes=file_bytes,
    )