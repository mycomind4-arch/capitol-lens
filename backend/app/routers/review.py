"""Private, read-only endpoints for the disclosure candidate review queue."""
import hmac
import os
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import DisclosureCandidate

router = APIRouter(prefix="/review", tags=["Private review"])

def require_review_token(x_review_token: Optional[str] = Header(None)):
    expected = os.environ.get("CAPITOL_LENS_REVIEW_TOKEN", "")
    if not expected:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Private review access is not configured.")
    if not x_review_token or not hmac.compare_digest(x_review_token, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Review access code is incorrect.")

@router.get("/candidates", dependencies=[Depends(require_review_token)])
def list_candidates(
    review_status: str = Query("pending_review", alias="status", max_length=32),
    skip: int = Query(0, ge=0),
    limit: int = Query(200, ge=1, le=500),
    db: Session = Depends(get_db),
):
    query = db.query(DisclosureCandidate)
    if review_status != "all":
        query = query.filter(DisclosureCandidate.review_status == review_status)
    total = query.count()
    rows = query.order_by(DisclosureCandidate.filing_date.desc().nullslast(), DisclosureCandidate.id.desc()).offset(skip).limit(limit).all()
    return {
        "total": total,
        "items": [{
            "id": row.id, "chamber": row.chamber, "filing_id": row.filing_id,
            "member_name": row.member_name,
            "filing_date": row.filing_date.isoformat() if row.filing_date else None,
            "source_url": row.source_url, "review_status": row.review_status,
            "payload": row.payload,
        } for row in rows],
    }
