from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.series import SeriesCreate, SeriesRead, SeriesUpdate
from app.services import series_service

router = APIRouter(prefix="/series", tags=["Series"])


@router.post("", response_model=SeriesRead, status_code=status.HTTP_201_CREATED)
def create_series(payload: SeriesCreate, db: Session = Depends(get_db)):
    return series_service.create_series(db, payload)


@router.get("", response_model=list[SeriesRead])
def list_series(
    publication_id: int | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    return series_service.list_series(
        db, publication_id=publication_id, skip=skip, limit=limit
    )


@router.get("/{series_id}", response_model=SeriesRead)
def get_series(series_id: int, db: Session = Depends(get_db)):
    return series_service.get_series(db, series_id)


@router.put("/{series_id}", response_model=SeriesRead)
def update_series(
    series_id: int, payload: SeriesUpdate, db: Session = Depends(get_db)
):
    return series_service.update_series(db, series_id, payload)


@router.delete("/{series_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_series(series_id: int, db: Session = Depends(get_db)):
    series_service.delete_series(db, series_id)