from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.publication import PublicationCreate, PublicationRead, PublicationUpdate
from app.services import publication_service

router = APIRouter(prefix="/publications", tags=["Publications"])


@router.post("", response_model=PublicationRead, status_code=status.HTTP_201_CREATED)
def create_publication(payload: PublicationCreate, db: Session = Depends(get_db)):
    return publication_service.create_publication(db, payload)


@router.get("", response_model=list[PublicationRead])
def list_publications(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    include_inactive: bool = False,
    db: Session = Depends(get_db),
):
    return publication_service.list_publications(
        db, skip=skip, limit=limit, include_inactive=include_inactive
    )


@router.get("/{publication_id}", response_model=PublicationRead)
def get_publication(publication_id: int, db: Session = Depends(get_db)):
    return publication_service.get_publication(db, publication_id)


@router.put("/{publication_id}", response_model=PublicationRead)
def update_publication(
    publication_id: int, payload: PublicationUpdate, db: Session = Depends(get_db)
):
    return publication_service.update_publication(db, publication_id, payload)


@router.delete("/{publication_id}", response_model=PublicationRead)
def delete_publication(publication_id: int, db: Session = Depends(get_db)):
    return publication_service.soft_delete_publication(db, publication_id)