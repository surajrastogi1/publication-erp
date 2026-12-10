from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.pricing import (
    DistributorPricingRead,
    DistributorPricingUpsert,
    PublicationPricingRead,
    PublicationPricingUpsert,
    QuoteRequest,
    QuoteResponse,
)
from app.services import pricing_service

router = APIRouter(prefix="/pricing", tags=["Pricing Engine"])


@router.put("/publications", response_model=PublicationPricingRead)
def set_publication_pricing(
    payload: PublicationPricingUpsert, db: Session = Depends(get_db)
):
    return pricing_service.set_publication_pricing(db, payload)


@router.get("/publications", response_model=list[PublicationPricingRead])
def list_publication_pricings(db: Session = Depends(get_db)):
    return pricing_service.list_publication_pricings(db)


@router.put("/distributors", response_model=DistributorPricingRead)
def set_distributor_pricing(
    payload: DistributorPricingUpsert, db: Session = Depends(get_db)
):
    return pricing_service.set_distributor_pricing(db, payload)


@router.get("/distributors", response_model=list[DistributorPricingRead])
def list_distributor_pricings(
    distributor_id: int | None = None, db: Session = Depends(get_db)
):
    return pricing_service.list_distributor_pricings(db, distributor_id=distributor_id)


@router.post("/calculate-quote", response_model=QuoteResponse)
def calculate_quote(payload: QuoteRequest, db: Session = Depends(get_db)):
    return pricing_service.calculate_quote(db, payload)