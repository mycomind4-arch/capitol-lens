"""CRUD endpoints for Congressional Members."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Member
from app.schemas import (
    MemberCreate,
    MemberUpdate,
    MemberResponse,
    MemberDetailResponse,
)

router = APIRouter(prefix="/members", tags=["Members"])


@router.get("", response_model=List[MemberResponse])
@router.get("/", response_model=List[MemberResponse])
def list_members(
    party: Optional[str] = Query(None, description="Filter by political party"),
    chamber: Optional[str] = Query(None, description="Filter by chamber (House/Senate)"),
    state: Optional[str] = Query(None, description="Filter by state abbreviation"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List all congressional members with optional party, chamber, and state filters."""
    query = db.query(Member)
    if party:
        query = query.filter(Member.party == party)
    if chamber:
        query = query.filter(Member.chamber == chamber)
    if state:
        query = query.filter(Member.state == state)
    return query.offset(skip).limit(limit).all()


@router.get("/{member_id}", response_model=MemberDetailResponse)
def get_member(member_id: int, db: Session = Depends(get_db)):
    """Get a single congressional member by ID with their trades and committees."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Member with ID {member_id} not found",
        )
    return member


@router.post("", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=MemberResponse, status_code=status.HTTP_201_CREATED)
def create_member(member_in: MemberCreate, db: Session = Depends(get_db)):
    """Create a new congressional member entry."""
    db_member = Member(**member_in.model_dump())
    db.add(db_member)
    db.commit()
    db.refresh(db_member)
    return db_member


@router.put("/{member_id}", response_model=MemberResponse)
def update_member(
    member_id: int, member_in: MemberUpdate, db: Session = Depends(get_db)
):
    """Update an existing congressional member."""
    db_member = db.query(Member).filter(Member.id == member_id).first()
    if not db_member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Member with ID {member_id} not found",
        )
    update_data = member_in.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_member, field, value)
    db.commit()
    db.refresh(db_member)
    return db_member


@router.delete("/{member_id}", status_code=status.HTTP_200_OK)
def delete_member(member_id: int, db: Session = Depends(get_db)):
    """Delete a congressional member record."""
    db_member = db.query(Member).filter(Member.id == member_id).first()
    if not db_member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Member with ID {member_id} not found",
        )
    db.delete(db_member)
    db.commit()
    return {"message": f"Member {member_id} deleted successfully"}
