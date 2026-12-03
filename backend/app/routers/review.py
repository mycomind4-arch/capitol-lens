"""Private endpoints for the disclosure candidate review queue."""
import hmac
import json
import os
from datetime import date, datetime
from typing import Optional, Union

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DisclosureCandidate, Member, Trade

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


@router.post("/approve-all", dependencies=[Depends(require_review_token)])
def approve_all_candidates(
    body: Union[dict, str] = Body(...),
    db: Session = Depends(get_db),
):
    """Promote the exact pending batch to trades after explicit UI confirmation."""
    # Accept both a JSON object and a JSON-encoded string from browser clients.
    if isinstance(body, str):
        try:
            body = json.loads(body)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Request body must contain valid JSON.")
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="Request body must be a JSON object.")
    if body.get("confirm") is not True:
        raise HTTPException(status_code=400, detail="Explicit confirmation is required.")
    expected_count = body.get("expected_count")
    if not isinstance(expected_count, int) or expected_count < 1:
        raise HTTPException(status_code=400, detail="A positive expected_count is required.")

    candidates = (
        db.query(DisclosureCandidate)
        .filter(DisclosureCandidate.review_status == "pending_review")
        .order_by(DisclosureCandidate.id.asc())
        .with_for_update()
        .all()
    )
    if len(candidates) != expected_count:
        raise HTTPException(
            status_code=409,
            detail=f"The pending queue changed. It now contains {len(candidates)} candidates; refresh before approving.",
        )

    prepared = []
    invalid = []
    for candidate in candidates:
        payload = candidate.payload or {}
        member_name = (candidate.member_name or payload.get("member_name") or "").strip()
        asset = (payload.get("asset") or "").strip()
        raw_date = payload.get("transaction_date")
        tx_date = None
        if raw_date:
            for date_format in ("%m/%d/%Y", "%Y-%m-%d"):
                try:
                    tx_date = datetime.strptime(raw_date, date_format).date()
                    break
                except (TypeError, ValueError):
                    continue
        tx_type = (payload.get("transaction_type") or "").strip().lower()
        low = payload.get("amount_min")
        high = payload.get("amount_max")
        try:
            low = int(low) if low is not None else None
            high = int(high) if high is not None else None
        except (TypeError, ValueError):
            low, high = None, None

        problems = []
        if not member_name:
            problems.append("member name missing")
        if not asset:
            problems.append("asset name missing")
        if not tx_date:
            problems.append("transaction date missing or invalid")
        if not tx_type:
            problems.append("transaction type missing")
        if low is None:
            problems.append("disclosed amount range missing or unreadable")
        if problems:
            invalid.append({"candidate_id": candidate.id, "problems": problems})
            continue

        prepared.append({
            "candidate": candidate,
            "member_name": member_name,
            "asset": asset,
            "ticker": payload.get("ticker"),
            "transaction_type": tx_type,
            "transaction_date": tx_date,
            "amount_low": low,
            "amount_high": high,
        })

    if invalid:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "No records were changed. Some candidates need individual review before bulk approval.",
                "invalid_count": len(invalid),
                "invalid_candidates": invalid,
            },
        )

    created = 0
    reused = 0
    try:
        for item in prepared:
            candidate = item["candidate"]
            member = (
                db.query(Member)
                .filter(Member.name.ilike(item["member_name"]))
                .filter(Member.chamber == "House")
                .first()
            )
            if not member:
                member = Member(name=item["member_name"], chamber="House")
                db.add(member)
                db.flush()

            source_document = candidate.source_url
            existing = (
                db.query(Trade)
                .filter(
                    Trade.member_id == member.id,
                    Trade.company_name == item["asset"],
                    Trade.ticker == item["ticker"],
                    Trade.transaction_type == item["transaction_type"],
                    Trade.transaction_date == item["transaction_date"],
                    Trade.amount_low == item["amount_low"],
                    Trade.amount_high == item["amount_high"],
                    Trade.source_document == source_document,
                )
                .first()
            )
            if existing:
                reused += 1
            else:
                db.add(Trade(
                    member_id=member.id,
                    ticker=item["ticker"],
                    company_name=item["asset"],
                    transaction_type=item["transaction_type"],
                    amount_low=item["amount_low"],
                    amount_high=item["amount_high"],
                    transaction_date=item["transaction_date"],
                    disclosure_date=candidate.filing_date,
                    source_document=source_document,
                ))
                created += 1

            candidate.review_status = "approved"
            candidate.reviewed_date = datetime.utcnow()

        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "approved": len(candidates),
        "trades_created": created,
        "existing_trades_reused": reused,
        "remaining_pending": 0,
    }
