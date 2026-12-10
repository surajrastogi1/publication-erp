from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.book import BookCreate, BookRead, BookUpdate
from app.services import book_service

router = APIRouter(prefix="/books", tags=["Books"])


@router.post("", response_model=BookRead, status_code=status.HTTP_201_CREATED)
def create_book(payload: BookCreate, db: Session = Depends(get_db)):
    return book_service.create_book(db, payload)


@router.get("", response_model=list[BookRead])
def list_books(
    publication_id: int | None = None,
    series_id: int | None = None,
    search: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    include_inactive: bool = False,
    db: Session = Depends(get_db),
):
    return book_service.list_books(
        db,
        publication_id=publication_id,
        series_id=series_id,
        search=search,
        skip=skip,
        limit=limit,
        include_inactive=include_inactive,
    )


@router.get("/{book_id}", response_model=BookRead)
def get_book(book_id: int, db: Session = Depends(get_db)):
    return book_service.get_book(db, book_id)


@router.put("/{book_id}", response_model=BookRead)
def update_book(
    book_id: int, payload: BookUpdate, db: Session = Depends(get_db)
):
    return book_service.update_book(db, book_id, payload)


@router.delete("/{book_id}", response_model=BookRead)
def delete_book(book_id: int, db: Session = Depends(get_db)):
    return book_service.soft_delete_book(db, book_id)