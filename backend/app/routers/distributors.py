from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.distributor import DistributorCreate, DistributorRead, DistributorUpdate
from app.services import distributor_service

router = APIRouter(prefix="/distributors", tags=["Distributors"])


@router.post("", response_model=DistributorRead, status_code=status.HTTP_201_CREATED)
def create_distributor(payload: DistributorCreate, db: Session = Depends(get_db)):
    return distributor_service.create_distributor(db, payload)


@router.get("", response_model=list[DistributorRead])
def list_distributors(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    city: str | None = None,
    include_inactive: bool = False,
    db: Session = Depends(get_db),
):
    return distributor_service.list_distributors(
        db, skip=skip, limit=limit, city=city, include_inactive=include_inactive
    )


@router.get("/{distributor_id}", response_model=DistributorRead)
def get_distributor(distributor_id: int, db: Session = Depends(get_db)):
    return distributor_service.get_distributor(db, distributor_id)


@router.put("/{distributor_id}", response_model=DistributorRead)
def update_distributor(
    distributor_id: int, payload: DistributorUpdate, db: Session = Depends(get_db)
):
    return distributor_service.update_distributor(db, distributor_id, payload)


@router.delete("/{distributor_id}", response_model=DistributorRead)
def delete_distributor(distributor_id: int, db: Session = Depends(get_db)):
    return distributor_service.soft_delete_distributor(db, distributor_id)