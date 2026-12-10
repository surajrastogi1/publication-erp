from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.distributor import Distributor
from app.schemas.distributor import DistributorCreate, DistributorUpdate


def create_distributor(db: Session, payload: DistributorCreate) -> Distributor:
    distributor = Distributor(**payload.model_dump())
    db.add(distributor)
    db.commit()
    db.refresh(distributor)
    return distributor


def list_distributors(
    db: Session,
    skip: int = 0,
    limit: int = 100,
    city: str | None = None,
    include_inactive: bool = False,
) -> list[Distributor]:
    stmt = select(Distributor)
    if not include_inactive:
        stmt = stmt.where(Distributor.is_active.is_(True))
    if city:
        stmt = stmt.where(Distributor.city.ilike(f"%{city}%"))
    stmt = stmt.order_by(Distributor.name.asc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def get_distributor(db: Session, distributor_id: int) -> Distributor:
    distributor = db.get(Distributor, distributor_id)
    if not distributor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Distributor with id {distributor_id} not found.",
        )
    return distributor


def update_distributor(
    db: Session, distributor_id: int, payload: DistributorUpdate
) -> Distributor:
    distributor = get_distributor(db, distributor_id)
    update_data = payload.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(distributor, field, value)

    db.commit()
    db.refresh(distributor)
    return distributor


def soft_delete_distributor(db: Session, distributor_id: int) -> Distributor:
    distributor = get_distributor(db, distributor_id)
    distributor.is_active = False
    db.commit()
    db.refresh(distributor)
    return distributor