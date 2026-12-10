from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.catalog import Publication, Series
from app.schemas.series import SeriesCreate, SeriesUpdate


def _ensure_publication_exists(db: Session, publication_id: int) -> None:
    if not db.get(Publication, publication_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Publication with id {publication_id} not found.",
        )


def create_series(db: Session, payload: SeriesCreate) -> Series:
    _ensure_publication_exists(db, payload.publication_id)
    series = Series(**payload.model_dump())
    db.add(series)
    try:
        db.commit()
        db.refresh(series)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Series '{payload.name}' already exists for this publication.",
        )
    return series


def list_series(
    db: Session,
    publication_id: int | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[Series]:
    stmt = select(Series)
    if publication_id is not None:
        stmt = stmt.where(Series.publication_id == publication_id)
    stmt = stmt.order_by(Series.name.asc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def get_series(db: Session, series_id: int) -> Series:
    series = db.get(Series, series_id)
    if not series:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Series with id {series_id} not found.",
        )
    return series


def update_series(db: Session, series_id: int, payload: SeriesUpdate) -> Series:
    series = get_series(db, series_id)
    update_data = payload.model_dump(exclude_unset=True)

    if "publication_id" in update_data:
        _ensure_publication_exists(db, update_data["publication_id"])

    for field, value in update_data.items():
        setattr(series, field, value)

    try:
        db.commit()
        db.refresh(series)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A series with that name already exists for this publication.",
        )
    return series


def delete_series(db: Session, series_id: int) -> None:
    series = get_series(db, series_id)
    db.delete(series)
    db.commit()