"""CRUD endpoints for Corporate Entities and Stock Analytics."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Company
from app.schemas import CompanyCreate, CompanyResponse

router = APIRouter(prefix="/companies", tags=["Companies"])


@router.get("", response_model=List[CompanyResponse])
@router.get("/", response_model=List[CompanyResponse])
def list_companies(
    sector: Optional[str] = Query(None, description="Filter by market sector"),
    industry: Optional[str] = Query(None, description="Filter by industry"),
    search: Optional[str] = Query(
        None, description="Search term for ticker or company name"
    ),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List all tracked companies with optional sector, industry, and name search filters."""
    query = db.query(Company)
    if sector:
        query = query.filter(Company.sector == sector)
    if industry:
        query = query.filter(Company.industry == industry)
    if search:
        search_pattern = f"%{search}%"
        query = query.filter(
            or_(
                Company.ticker.ilike(search_pattern),
                Company.company_name.ilike(search_pattern),
            )
        )
    return query.offset(skip).limit(limit).all()


@router.get("/{ticker}", response_model=CompanyResponse)
def get_company(ticker: str, db: Session = Depends(get_db)):
    """Get company details by ticker symbol or unique ID."""
    clean_ticker = ticker.strip().upper()
    company = db.query(Company).filter(Company.ticker == clean_ticker).first()

    # Fallback to lookup by ID if ticker is numeric and not found by symbol
    if not company and ticker.isdigit():
        company = db.query(Company).filter(Company.id == int(ticker)).first()

    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company '{ticker}' not found",
        )
    return company


@router.post("", response_model=CompanyResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=CompanyResponse, status_code=status.HTTP_201_CREATED)
def create_company(company_in: CompanyCreate, db: Session = Depends(get_db)):
    """Register a new company entity."""
    clean_ticker = company_in.ticker.strip().upper()
    existing = db.query(Company).filter(Company.ticker == clean_ticker).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Company with ticker '{clean_ticker}' already exists",
        )

    company_data = company_in.model_dump()
    company_data["ticker"] = clean_ticker
    db_company = Company(**company_data)
    db.add(db_company)
    db.commit()
    db.refresh(db_company)
    return db_company
