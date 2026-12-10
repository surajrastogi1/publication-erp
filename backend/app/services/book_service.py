from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.catalog import Book, Publication, Series
from app.schemas.book import BookCreate, BookUpdate


def _validate_catalog_links(
    db: Session, publication_id: int, series_id: int | None
) -> None:
    if not db.get(Publication, publication_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Publication with id {publication_id} not found.",
        )

    if series_id is not None:
        series = db.get(Series, series_id)
        if not series:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Series with id {series_id} not found.",
            )
        if series.publication_id != publication_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected series does not belong to the specified publication.",
            )


def create_book(db: Session, payload: BookCreate) -> Book:
    _validate_catalog_links(db, payload.publication_id, payload.series_id)
    book = Book(**payload.model_dump())
    db.add(book)
    try:
        db.commit()
        db.refresh(book)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A book with ISBN '{payload.isbn}' already exists.",
        )
    return book


def list_books(
    db: Session,
    publication_id: int | None = None,
    series_id: int | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 100,
    include_inactive: bool = False,
) -> list[Book]:
    stmt = select(Book)
    if not include_inactive:
        stmt = stmt.where(Book.is_active.is_(True))
    if publication_id is not None:
        stmt = stmt.where(Book.publication_id == publication_id)
    if series_id is not None:
        stmt = stmt.where(Book.series_id == series_id)
    if search:
        stmt = stmt.where(Book.title.ilike(f"%{search}%"))

    stmt = stmt.order_by(Book.title.asc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def get_book(db: Session, book_id: int) -> Book:
    book = db.get(Book, book_id)
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id {book_id} not found.",
        )
    return book


def update_book(db: Session, book_id: int, payload: BookUpdate) -> Book:
    book = get_book(db, book_id)
    update_data = payload.model_dump(exclude_unset=True)

    target_pub_id = update_data.get("publication_id", book.publication_id)
    target_series_id = update_data.get("series_id", book.series_id)
    _validate_catalog_links(db, target_pub_id, target_series_id)

    for field, value in update_data.items():
        setattr(book, field, value)

    try:
        db.commit()
        db.refresh(book)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another book with that ISBN already exists.",
        )
    return book


def soft_delete_book(db: Session, book_id: int) -> Book:
    book = get_book(db, book_id)
    book.is_active = False
    db.commit()
    db.refresh(book)
    return book
