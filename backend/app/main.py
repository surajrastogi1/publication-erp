from fastapi import FastAPI,Depends
from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware

from app.database import get_db
from app.routers import book, distributors, pricing, publications, series, pdf_bills, invoice

app = FastAPI(title="Publication ERP API", version="0.1.0")

# Allow requests from the React Vite dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(publications.router)
app.include_router(distributors.router)
app.include_router(series.router)
app.include_router(book.router)
app.include_router(pricing.router)
app.include_router(pdf_bills.router)
app.include_router(invoice.router)

@app.get("/")
def health_check():
    return {"status": "ok", "service": "publication-erp-backend"}

@app.get("/api/health_db")
def health_check_db(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "connected"}