"""Financial Intelligence and Pattern Detection endpoints.

Provides aggregated dashboard data, anomaly analysis, committee exposure
scoring, and a natural language research interface for congressional trading data.
"""

import json
import os
from collections import Counter, defaultdict
from datetime import date, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    Alert,
    Committee,
    Bill,
    Company,
    Member,
    MemberCommittee,
    Trade,
    DisclosureCandidate,
    Vote,
)

router = APIRouter(prefix="/intelligence", tags=["Intelligence"])


# ─── Helpers ───────────────────────────────────────────────────────────────────

COMMITTEE_SECTOR_MAP = {
    "Armed Services": ["Defense"],
    "Intelligence": ["Defense", "Technology"],
    "Appropriations": ["Defense", "Energy", "Healthcare", "Technology", "Finance"],
    "Financial Services": ["Finance"],
    "Banking, Housing, Urban Affairs": ["Finance"],
    "Energy and Commerce": ["Energy", "Healthcare", "Technology"],
    "Energy and Natural Resources": ["Energy"],
    "Judiciary": ["Technology", "Finance"],
    "Finance": ["Finance", "Healthcare"],
    "Budget": ["Defense", "Finance"],
    "Oversight": ["Technology", "Finance"],
    "Rules": [],
}

SECTOR_ORDER = ["Defense", "Energy", "Healthcare", "Technology", "Finance", "Consumer", "Industrial", "Other"]


def _sector_for_ticker(ticker: str, db: Session) -> str:
    """Look up the sector for a given ticker from the companies table."""
    company = db.query(Company).filter(Company.ticker == ticker).first()
    if company and company.sector:
        return company.sector
    return "Other"


def _member_committees(member_id: int, db: Session) -> List[str]:
    """Return list of committee names for a member."""
    rows = (
        db.query(Committee.name)
        .join(MemberCommittee, MemberCommittee.committee_id == Committee.id)
        .filter(MemberCommittee.member_id == member_id)
        .all()
    )
    return [r[0] for r in rows]


# ─── Request / Response models ──────────────────────────────────────────────────

class ResearchRequest(BaseModel):
    query: str


class AnalyzeTimingRequest(BaseModel):
    trade_id: int


# ─── Endpoints ──────────────────────────────────────────────────────────────────

@router.get("/alerts")
def list_alerts(
    min_score: Optional[int] = Query(None, ge=0, le=100),
    member_id: Optional[int] = Query(None),
    alert_type: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List intelligence alerts, optionally filtered by score, member, or type."""
    query = db.query(Alert)
    if min_score is not None:
        query = query.filter(Alert.pattern_score >= min_score)
    if member_id is not None:
        query = query.filter(Alert.member_id == member_id)
    if alert_type:
        query = query.filter(Alert.alert_type == alert_type)

    alerts = (
        query.order_by(Alert.pattern_score.desc().nulls_last())
        .offset(skip)
        .limit(limit)
        .all()
    )

    result = []
    for a in alerts:
        member = db.query(Member).filter(Member.id == a.member_id).first()
        result.append({
            "id": a.id,
            "member_id": a.member_id,
            "member_name": member.name if member else None,
            "trade_id": a.trade_id,
            "alert_type": a.alert_type,
            "description": a.description,
            "pattern_score": a.pattern_score,
            "created_date": a.created_date.isoformat() if a.created_date else None,
        })
    return result


@router.get("/summary")
def get_intelligence_summary(db: Session = Depends(get_db)):
    """High-level statistics across the platform."""
    total_members = db.query(Member).count()
    total_trades = db.query(Trade).count()
    total_companies = db.query(Company).count()
    total_alerts = db.query(Alert).count()
    high_risk = db.query(Alert).filter(Alert.pattern_score >= 75).count()

    return {
        "total_members": total_members,
        "total_trades": total_trades,
        "total_companies": total_companies,
        "total_alerts": total_alerts,
        "high_risk_alerts": high_risk,
    }


@router.get("/dashboard")
def get_dashboard(db: Session = Depends(get_db)):
    """Aggregated dashboard data — stats, recent trades, top alerts, sector breakdown."""
    today = date.today()
    cutoff = today - timedelta(days=30)

    # Stats
    total_members = db.query(Member).count()
    total_trades = db.query(Trade).count()
    total_alerts = db.query(Alert).count()
    recent_trades_count = db.query(Trade).filter(Trade.transaction_date >= cutoff).count()

    # Recent trades (last 10)
    recent_trades_q = (
        db.query(Trade)
        .order_by(Trade.transaction_date.desc().nulls_last())
        .limit(10)
        .all()
    )
    recent_trades = []
    for t in recent_trades_q:
        m = db.query(Member).filter(Member.id == t.member_id).first()
        recent_trades.append({
            "id": t.id,
            "member_id": t.member_id,
            "member_name": m.name if m else None,
            "ticker": t.ticker,
            "company_name": t.company_name,
            "transaction_type": t.transaction_type,
            "amount_low": t.amount_low,
            "amount_high": t.amount_high,
            "transaction_date": t.transaction_date.isoformat() if t.transaction_date else None,
            "disclosure_date": t.disclosure_date.isoformat() if t.disclosure_date else None,
        })

    # Top alerts (by score, top 8)
    top_alerts_q = (
        db.query(Alert)
        .order_by(Alert.pattern_score.desc().nulls_last())
        .limit(8)
        .all()
    )
    top_alerts = []
    for a in top_alerts_q:
        m = db.query(Member).filter(Member.id == a.member_id).first()
        top_alerts.append({
            "id": a.id,
            "member_id": a.member_id,
            "member_name": m.name if m else None,
            "alert_type": a.alert_type,
            "description": a.description,
            "pattern_score": a.pattern_score,
            "created_date": a.created_date.isoformat() if a.created_date else None,
        })

    # Sector breakdown
    all_trades = db.query(Trade).all()
    sector_counts = Counter()
    for t in all_trades:
        sector = _sector_for_ticker(t.ticker, db) if t.ticker else "Other"
        sector_counts[sector] += 1

    sector_breakdown = [
        {"name": s, "value": sector_counts.get(s, 0)}
        for s in SECTOR_ORDER
        if sector_counts.get(s, 0) > 0
    ]

    return {
        "stats": {
            "trades_today": recent_trades_count,
            "total_trades": total_trades,
            "active_alerts": total_alerts,
            "total_members": total_members,
            "pending_review_candidates": db.query(DisclosureCandidate).filter(DisclosureCandidate.review_status == "pending_review").count(),
            "active_members": db.query(Member.id)
            .join(Trade, Trade.member_id == Member.id)
            .distinct()
            .count(),
        },
        "recent_trades": recent_trades,
        "top_alerts": top_alerts,
        "sector_breakdown": sector_breakdown,
    }


@router.post("/analyze-timing")
def analyze_timing(req: AnalyzeTimingRequest, db: Session = Depends(get_db)):
    """Analyze a specific trade for timing anomalies relative to committee votes."""
    trade = db.query(Trade).filter(Trade.id == req.trade_id).first()
    if not trade:
        raise HTTPException(status_code=404, detail=f"Trade {req.trade_id} not found")

    member = db.query(Member).filter(Member.id == trade.member_id).first()
    member_name = member.name if member else "Unknown"
    committees = _member_committees(trade.member_id, db)
    sector = _sector_for_ticker(trade.ticker, db) if trade.ticker else "Other"

    # Find votes near the trade date
    votes = (
        db.query(Vote, Bill)
        .join(Bill, Bill.id == Vote.bill_id)
        .filter(Vote.member_id == trade.member_id)
        .all()
    )

    anomalies = []
    for vote, bill in votes:
        if vote.vote_date and trade.transaction_date:
            days_diff = (vote.vote_date - trade.transaction_date).days
            if 0 < days_diff <= 60:
                # Check committee-sector overlap
                committee_overlap = False
                for c in committees:
                    mapped_sectors = COMMITTEE_SECTOR_MAP.get(c, [])
                    if sector in mapped_sectors:
                        committee_overlap = True
                        break

                score = 0
                factors = []

                # Timing factor (closer = higher)
                if days_diff <= 7:
                    score += 40
                    factors.append(f"Trade {days_diff}d before vote (very close)")
                elif days_diff <= 14:
                    score += 30
                    factors.append(f"Trade {days_diff}d before vote")
                elif days_diff <= 30:
                    score += 20
                    factors.append(f"Trade {days_diff}d before vote")
                else:
                    score += 10
                    factors.append(f"Trade {days_diff}d before vote")

                # Committee overlap
                if committee_overlap:
                    score += 35
                    factors.append(f"Member's committee has {sector} jurisdiction")
                else:
                    score += 5

                # Trade size
                if trade.amount_high and trade.amount_high >= 50000:
                    score += 15
                    factors.append("Large trade amount ($50k+)")
                elif trade.amount_high and trade.amount_high >= 15000:
                    score += 10
                    factors.append("Notable trade amount")
                else:
                    score += 5

                # Bill relevance to sector
                if sector.lower() in (bill.title or "").lower():
                    score += 10
                    factors.append(f"Bill '{bill.bill_number}' appears sector-relevant")

                anomalies.append({
                    "bill_number": bill.bill_number,
                    "bill_title": bill.title,
                    "vote_date": vote.vote_date.isoformat() if vote.vote_date else None,
                    "days_before_vote": days_diff,
                    "committee_overlap": committee_overlap,
                    "pattern_score": min(score, 100),
                    "factors": factors,
                })

    anomalies.sort(key=lambda x: x["pattern_score"], reverse=True)

    return {
        "trade_id": trade.id,
        "member_name": member_name,
        "ticker": trade.ticker,
        "sector": sector,
        "committees": committees,
        "anomalies": anomalies,
        "max_score": anomalies[0]["pattern_score"] if anomalies else 0,
    }


@router.post("/exposure/{member_id}")
def calculate_exposure(member_id: int, db: Session = Depends(get_db)):
    """Calculate a member's portfolio exposure by sector and committee overlap."""
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail=f"Member {member_id} not found")

    trades = db.query(Trade).filter(Trade.member_id == member_id).all()
    committees = _member_committees(member_id, db)

    if not trades:
        return {
            "member_name": member.name,
            "portfolio_exposure": {},
            "committee_overlap": [],
            "ai_analysis": "No trades recorded for this member.",
        }

    # Calculate sector exposure by trade count
    sector_counts = Counter()
    for t in trades:
        sector = _sector_for_ticker(t.ticker, db) if t.ticker else "Other"
        sector_counts[sector] += 1

    total = sum(sector_counts.values())
    portfolio_exposure = {
        s: round((c / total) * 100, 1) for s, c in sector_counts.items()
    }

    # Committee-sector overlap
    committee_overlap = []
    for c in committees:
        mapped_sectors = COMMITTEE_SECTOR_MAP.get(c, [])
        for ms in mapped_sectors:
            if ms in portfolio_exposure:
                overlap_score = portfolio_exposure[ms]
                committee_overlap.append({
                    "committee": c,
                    "sector": ms,
                    "overlap_score": overlap_score,
                })

    committee_overlap.sort(key=lambda x: x["overlap_score"], reverse=True)

    # AI analysis text (rule-based, no LLM)
    analysis_parts = []
    if committee_overlap:
        top = committee_overlap[0]
        analysis_parts.append(
            f"Member's portfolio has {top['overlap_score']}% exposure to {top['sector']}, "
            f"which falls under their {top['committee']} committee jurisdiction."
        )
    if any(s in portfolio_exposure for s in ["Defense"]):
        analysis_parts.append("Defense sector exposure detected — review against Armed Services or Intelligence committee activity.")
    if portfolio_exposure.get("Technology", 0) > 30:
        analysis_parts.append("High technology sector concentration — monitor for semiconductor/AI legislation correlation.")

    ai_analysis = " ".join(analysis_parts) if analysis_parts else "No significant committee-portfolio conflicts detected."

    return {
        "member_name": member.name,
        "portfolio_exposure": portfolio_exposure,
        "committee_overlap": committee_overlap,
        "ai_analysis": ai_analysis,
    }


@router.post("/research")
def research(req: ResearchRequest, db: Session = Depends(get_db)):
    """Natural language research query across congressional trading data.

    Uses rule-based parsing to extract filters from the query, then applies them
    to the trade database. Falls back to OpenAI API if available for richer summaries.
    """
    query = req.query.lower().strip()

    # ─── Rule-based filter extraction ───────────────────────────────────────
    filters = {}

    # Ticker extraction (look for stock-like patterns)
    import re
    ticker_matches = re.findall(r'\b([A-Z]{2,5})\b', req.query)
    # Filter to known tickers
    known_tickers = {c.ticker for c in db.query(Company).all()}
    extracted_tickers = [t for t in ticker_matches if t in known_tickers]
    if extracted_tickers:
        filters["tickers"] = extracted_tickers

    # Sector keywords
    sector_keywords = {
        "semiconductor": "Technology",
        "semiconductors": "Technology",
        "chip": "Technology",
        "chips": "Technology",
        "defense": "Defense",
        "military": "Defense",
        "energy": "Energy",
        "oil": "Energy",
        "gas": "Energy",
        "healthcare": "Healthcare",
        "pharma": "Healthcare",
        "pharmaceutical": "Healthcare",
        "finance": "Finance",
        "banking": "Finance",
        "bank": "Finance",
    }
    matched_sectors = set()
    for kw, sector in sector_keywords.items():
        if kw in query:
            matched_sectors.add(sector)
    if matched_sectors:
        filters["sectors"] = matched_sectors

    # Transaction type
    if "buy" in query or "purchase" in query or "bought" in query:
        filters["transaction_type"] = "purchase"
    elif "sell" in query or "sale" in query or "sold" in query:
        filters["transaction_type"] = "sale"

    # ─── Apply filters ──────────────────────────────────────────────────────
    trades_q = db.query(Trade)

    if "tickers" in filters:
        trades_q = trades_q.filter(Trade.ticker.in_(filters["tickers"]))

    if "sectors" in filters:
        sector_tickers = {
            c.ticker for c in db.query(Company).filter(Company.sector.in_(filters["sectors"])).all()
        }
        if sector_tickers:
            trades_q = trades_q.filter(Trade.ticker.in_(sector_tickers))

    if "transaction_type" in filters:
        trades_q = trades_q.filter(Trade.transaction_type == filters["transaction_type"])

    trades = trades_q.order_by(Trade.transaction_date.desc().nulls_last()).limit(50).all()

    # ─── Build response ──────────────────────────────────────────────────────
    member_ids = {t.member_id for t in trades}
    member_names = {}
    for mid in member_ids:
        m = db.query(Member).filter(Member.id == mid).first()
        if m:
            member_names[mid] = m.name

    trade_results = []
    for t in trades:
        trade_results.append({
            "id": t.id,
            "member_id": t.member_id,
            "member_name": member_names.get(t.member_id, "Unknown"),
            "ticker": t.ticker,
            "company_name": t.company_name,
            "transaction_type": t.transaction_type,
            "amount_low": t.amount_low,
            "amount_high": t.amount_high,
            "transaction_date": t.transaction_date.isoformat() if t.transaction_date else None,
            "disclosure_date": t.disclosure_date.isoformat() if t.disclosure_date else None,
        })

    # Try OpenAI for summary if available
    summary = None
    openai_key = os.environ.get("OPENAI_API_KEY")
    if openai_key and trades:
        try:
            import openai
            client = openai.OpenAI(api_key=openai_key)
            trade_summary_data = "\n".join(
                f"- {t['member_name']}: {t['transaction_type']} {t['ticker']} on {t['transaction_date']}"
                for t in trade_results[:30]
            )
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a congressional financial intelligence assistant. "
                            "You analyze publicly disclosed trading data. "
                            "You flag patterns but never accuse individuals. "
                            "Provide concise, factual summaries."
                        )
                    },
                    {
                        "role": "user",
                        "content": f"Query: {req.query}\n\nTrades found:\n{trade_summary_data}\n\nProvide a concise summary.",
                    },
                ],
                max_tokens=300,
            )
            summary = resp.choices[0].message.content
        except Exception:
            pass

    # Fallback summary
    if not summary:
        tickers_traded = set(t["ticker"] for t in trade_results if t["ticker"])
        summary = (
            f"Found {len(trade_results)} transactions across {len(member_ids)} members. "
            f"Tickers involved: {', '.join(sorted(tickers_traded)) if tickers_traded else 'none'}. "
            f"Filters applied: {json.dumps(filters, default=list) if filters else 'none'}."
        )

    return {
        "count": len(trade_results),
        "member_count": len(member_ids),
        "summary": summary,
        "trades": trade_results,
        "filters_applied": {k: list(v) if isinstance(v, set) else v for k, v in filters.items()},
    }
