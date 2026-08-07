"""CRUD endpoints for Congressional Financial Trades."""

from datetime import date, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Trade, Member
from app.schemas import TradeCreate, TradeResponse

router = APIRouter(prefix="/trades", tags=["Trades"])


@router.get("", response_model=List[TradeResponse])
@router.get("/", response_model=List[TradeResponse])
def list_trades(
    member_id: Optional[int] = Query(None, description="Filter by member ID"),
    ticker: Optional[str] = Query(None, description="Filter by stock ticker symbol"),
    transaction_type: Optional[str] = Query(
        None, description="Filter by transaction type (buy/sale/exchange)"
    ),
    start_date: Optional[date] = Query(
        None, description="Filter trades on or after date (YYYY-MM-DD)"
    ),
    end_date: Optional[date] = Query(
        None, description="Filter trades on or before date (YYYY-MM-DD)"
    ),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List all financial trades with optional member, ticker, type, and date range filters."""
    query = db.query(Trade)
    if member_id is not None:
        query = query.filter(Trade.member_id == member_id)
    if ticker:
        query = query.filter(Trade.ticker.ilike(f"%{ticker}%"))
    if transaction_type:
        query = query.filter(Trade.transaction_type == transaction_type)
    if start_date:
        query = query.filter(Trade.transaction_date >= start_date)
    if end_date:
        query = query.filter(Trade.transaction_date <= end_date)

    return (
        query.order_by(Trade.transaction_date.desc().nulls_last())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.get("/recent/{days}", response_model=List[TradeResponse])
def get_recent_trades(
    days: int,
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Retrieve trades executed or disclosed within the past N days."""
    if days < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Days parameter must be a positive integer",
        )
    cutoff_date = date.today() - timedelta(days=days)
    trades = (
        db.query(Trade)
        .filter(
            or_(
                Trade.transaction_date >= cutoff_date,
                Trade.disclosure_date >= cutoff_date,
            )
        )
        .order_by(Trade.transaction_date.desc().nulls_last())
        .limit(limit)
        .all()
    )
    return trades


@router.get("/{trade_id}", response_model=TradeResponse)
def get_trade(trade_id: int, db: Session = Depends(get_db)):
    """Get details for a single financial trade by ID."""
    trade = db.query(Trade).filter(Trade.id == trade_id).first()
    if not trade:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Trade with ID {trade_id} not found",
        )
    return trade


@router.post("", response_model=TradeResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=TradeResponse, status_code=status.HTTP_201_CREATED)
def create_trade(trade_in: TradeCreate, db: Session = Depends(get_db)):
    """Record a new congressional trade transaction."""
    member = db.query(Member).filter(Member.id == trade_in.member_id).first()
    if not member:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Member with ID {trade_in.member_id} does not exist",
        )
    db_trade = Trade(**trade_in.model_dump())
    db.add(db_trade)
    db.commit()
    db.refresh(db_trade)
    return db_trade
