from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.catalog import Publication
from app.schemas.publication import PublicationCreate, PublicationUpdate


def create_publication(db: Session, payload: PublicationCreate) -> Publication:
    publication = Publication(**payload.model_dump())
    db.add(publication)
    try:
        db.commit()
        db.refresh(publication)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Publication '{payload.name}' already exists.",
        )
    return publication


def list_publications(
    db: Session, skip: int = 0, limit: int = 100, include_inactive: bool = False
) -> list[Publication]:
    stmt = select(Publication)
    if not include_inactive:
        stmt = stmt.where(Publication.is_active.is_(True))
    stmt = stmt.order_by(Publication.name.asc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def get_publication(db: Session, publication_id: int) -> Publication:
    publication = db.get(Publication, publication_id)
    if not publication:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Publication with id {publication_id} not found.",
        )
    return publication


def update_publication(
    db: Session, publication_id: int, payload: PublicationUpdate
) -> Publication:
    publication = get_publication(db, publication_id)
    update_data = payload.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(publication, field, value)

    try:
        db.commit()
        db.refresh(publication)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another publication with that name already exists.",
        )
    return publication


def soft_delete_publication(db: Session, publication_id: int) -> Publication:
    publication = get_publication(db, publication_id)
    publication.is_active = False
    db.commit()
    db.refresh(publication)
    return publication