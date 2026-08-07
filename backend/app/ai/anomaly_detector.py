"""Suspicious timing anomaly detector for congressional financial trades.

Uses rule-based scoring to calculate a pattern score (0-100) indicating potential
timing anomalies relative to committee hearing/vote dates, jurisdiction overlap,
trade direction alignment, and transaction magnitude.
"""

import json
import logging
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple, Union

from app.market_data.yfinance_client import map_sector

logger = logging.getLogger(__name__)

# Standard committee to sector mapping for jurisdiction overlap evaluation
COMMITTEE_SECTOR_MAP: Dict[str, str] = {
    "Armed Services": "Defense",
    "House Armed Services": "Defense",
    "Senate Armed Services": "Defense",
    "Defense Appropriations": "Defense",
    "Intelligence": "Defense",
    "Veterans' Affairs": "Defense",
    "Energy and Commerce": "Energy",
    "House Energy and Commerce": "Energy",
    "Senate Energy and Natural Resources": "Energy",
    "Energy and Natural Resources": "Energy",
    "Environment and Public Works": "Energy",
    "Health, Education, Labor, and Pensions": "Healthcare",
    "Senate HELP": "Healthcare",
    "HELP": "Healthcare",
    "Commerce, Science, and Transportation": "Technology",
    "House Science, Space, and Technology": "Technology",
    "Science, Space, and Technology": "Technology",
    "Financial Services": "Finance",
    "House Financial Services": "Finance",
    "Senate Banking, Housing, and Urban Affairs": "Finance",
    "Banking, Housing, and Urban Affairs": "Finance",
    "Ways and Means": "Finance",
    "Senate Finance": "Finance",
    "Agriculture": "Consumer",
    "House Agriculture": "Consumer",
    "Senate Agriculture, Nutrition, and Forestry": "Consumer",
    "Transportation and Infrastructure": "Industrial",
    "House Transportation and Infrastructure": "Industrial",
    "Small Business": "Industrial",
    "Oversight": "Other",
    "Appropriations": "Finance",
    "Rules": "Other",
    "Judiciary": "Other",
}


class AnomalyDetector:
    """Rule-based pattern scoring engine for congressional trades."""

    def __init__(self):
        """Initialize AnomalyDetector."""
        pass

    def _to_dict(self, obj: Any) -> Dict[str, Any]:
        """Convert ORM model or dict to dictionary representation."""
        if isinstance(obj, dict):
            return obj
        res = {}
        for attr in [
            "id",
            "member_id",
            "ticker",
            "company_name",
            "transaction_type",
            "amount_low",
            "amount_high",
            "transaction_date",
            "disclosure_date",
            "sector",
            "company_sector",
            "vote_date",
            "vote_position",
            "committee_assignments",
            "name",
        ]:
            if hasattr(obj, attr):
                res[attr] = getattr(obj, attr)
        return res

    def _parse_date(self, val: Any) -> Optional[date]:
        """Parse various date formats to datetime.date object."""
        if not val:
            return None
        if isinstance(val, datetime):
            return val.date()
        if isinstance(val, date):
            return val
        if isinstance(val, str):
            try:
                clean_str = val.split("T")[0].strip()
                return datetime.strptime(clean_str, "%Y-%m-%d").date()
            except Exception:
                return None
        return None

    def _estimate_amount(self, trade_dict: Dict[str, Any]) -> float:
        """Estimate numeric dollar value of trade from low/high bounds or string."""
        low = trade_dict.get("amount_low")
        high = trade_dict.get("amount_high")

        if low is not None and high is not None:
            return float((low + high) / 2)
        if low is not None:
            return float(low)
        if high is not None:
            return float(high)

        # Parse string amount if present
        amt_str = str(trade_dict.get("amount", trade_dict.get("value", "")))
        if "$1,000,001" in amt_str or "1M" in amt_str:
            return 1000000.0
        if "$500,001" in amt_str:
            return 750000.0
        if "$250,001" in amt_str or "$100,001" in amt_str:
            return 175000.0
        if "$50,001" in amt_str or "$15,001" in amt_str:
            return 32500.0
        if "$1,001" in amt_str:
            return 8000.0

        return 10000.0  # default assumption if missing

    def detect_timing_anomaly(
        self,
        trade: Union[Dict[str, Any], Any],
        member_committees: List[Union[str, Dict[str, Any]]],
        member_votes: List[Union[Dict[str, Any], Any]],
    ) -> Dict[str, Any]:
        """Calculate pattern score (0-100) indicating potential timing anomaly for a trade.

        Scoring Breakdown (Max 100 Points):
        1. Proximity Factor (Up to 35 Points):
           Measures the number of calendar days between the trade execution date
           and the member's nearest committee vote or legislative hearing.
           - Same day / 1 day: 32-35 points
           - Within 3 days: 28 points
           - Within 7 days: 20 points
           - Within 14 days: 12 points
           - Within 30 days: 5 points
           - > 30 days or no votes: 0 points

        2. Sector Overlap Factor (Up to 30 Points):
           Measures whether the traded company's industry sector matches the member's
           assigned committee jurisdictions (e.g. Lockheed Martin trade by Armed Services member).
           - Direct committee jurisdiction match: 30 points
           - Related / broad committee match: 15 points
           - No overlap: 0 points

        3. Trade Direction Factor (Up to 20 Points):
           Evaluates whether trade direction (buy vs sell) aligns with legislative actions
           or post-trade price shifts (e.g. buying before favorable legislative vote/subsidy bill).
           - Aligned direction (buying before positive vote/spending bill or selling before regulatory vote): 20 points
           - Partial / baseline alignment: 5 points
           - Neutral / unaligned: 0 points

        4. Trade Magnitude Factor (Up to 15 Points):
           Evaluates the financial size of the trade relative to standard Congressional trades.
           - > $1,000,000: 15 points
           - $250,000 - $1,000,000: 12 points
           - $100,000 - $250,000: 8 points
           - $15,000 - $100,000: 4 points
           - < $15,000: 2 points

        Args:
            trade: Trade dict or ORM object with ticker, dates, amount, sector.
            member_committees: List of committee names or committee dicts/objects.
            member_votes: List of member vote/hearing dicts or ORM objects.

        Returns:
            Dict with pattern_score (0-100) and detailed factor breakdown.
        """
        trade_dict = self._to_dict(trade)
        trade_date = self._parse_date(
            trade_dict.get("transaction_date") or trade_dict.get("date")
        )

        # Determine traded company sector
        raw_sector = trade_dict.get("company_sector") or trade_dict.get("sector")
        trade_sector = map_sector(raw_sector)

        # ── 1. Proximity Score (Max 35) ──────────────────────────────────────────
        proximity_score = 0
        min_days = None
        nearest_vote_info = None

        if trade_date and member_votes:
            for vote in member_votes:
                v_dict = self._to_dict(vote)
                v_date = self._parse_date(
                    v_dict.get("vote_date") or v_dict.get("date")
                )
                if not v_date:
                    continue

                diff = abs((trade_date - v_date).days)
                if min_days is None or diff < min_days:
                    min_days = diff
                    nearest_vote_info = {
                        "date": v_date.strftime("%Y-%m-%d"),
                        "days_diff": diff,
                        "bill_id": v_dict.get("bill_id"),
                        "position": v_dict.get("vote_position"),
                    }

        if min_days is not None:
            if min_days == 0:
                proximity_score = 35
            elif min_days <= 1:
                proximity_score = 32
            elif min_days <= 3:
                proximity_score = 28
            elif min_days <= 7:
                proximity_score = 20
            elif min_days <= 14:
                proximity_score = 12
            elif min_days <= 30:
                proximity_score = 5

        # ── 2. Sector Overlap Score (Max 30) ─────────────────────────────────────
        sector_score = 0
        matched_committee = None

        # Parse committee list
        committee_names: List[str] = []
        for c in member_committees:
            if isinstance(c, str):
                # May be JSON string or simple name
                if c.startswith("["):
                    try:
                        parsed = json.loads(c)
                        committee_names.extend(parsed)
                    except Exception:
                        committee_names.append(c)
                else:
                    committee_names.append(c)
            elif isinstance(c, dict):
                committee_names.append(c.get("name", ""))
            elif hasattr(c, "name"):
                committee_names.append(getattr(c, "name", ""))
            elif hasattr(c, "committee") and hasattr(c.committee, "name"):
                committee_names.append(c.committee.name)

        for comm in committee_names:
            comm_clean = comm.strip()
            # Map committee to sector
            comm_sector = None
            for comm_key, target_sec in COMMITTEE_SECTOR_MAP.items():
                if comm_key.lower() in comm_clean.lower():
                    comm_sector = target_sec
                    break

            if comm_sector and comm_sector == trade_sector:
                sector_score = 30
                matched_committee = comm_clean
                break
            elif comm_sector and comm_sector in ["Defense", "Technology", "Energy"] and trade_sector in ["Defense", "Technology", "Energy"]:
                # High-tech / defense crossover match
                if sector_score < 15:
                    sector_score = 15
                    matched_committee = comm_clean

        # ── 3. Trade Direction Score (Max 20) ────────────────────────────────────
        direction_score = 0
        alignment_reason = "Neutral direction baseline"
        t_type = str(trade_dict.get("transaction_type", "")).lower()

        if proximity_score >= 12 or sector_score >= 15:
            # If trade occurs near a vote or within committee jurisdiction
            if "buy" in t_type or "purchase" in t_type:
                direction_score = 20
                alignment_reason = (
                    "Purchase executed near legislative activity / committee jurisdiction"
                )
            elif "sell" in t_type or "sale" in t_type:
                direction_score = 15
                alignment_reason = (
                    "Sale executed near legislative activity / committee jurisdiction"
                )
            else:
                direction_score = 10
                alignment_reason = "Exchange or trade executed near legislative activity"

        # ── 4. Trade Size Score (Max 15) ─────────────────────────────────────────
        estimated_amt = self._estimate_amount(trade_dict)
        size_score = 2

        if estimated_amt >= 1000000:
            size_score = 15
        elif estimated_amt >= 250000:
            size_score = 12
        elif estimated_amt >= 100000:
            size_score = 8
        elif estimated_amt >= 15000:
            size_score = 4

        # ── Total Pattern Score Calculation ─────────────────────────────────────
        total_score = min(
            100, proximity_score + sector_score + direction_score + size_score
        )

        factors = {
            "timing_proximity": {
                "score": proximity_score,
                "min_days_to_vote": min_days,
                "nearest_vote": nearest_vote_info,
            },
            "sector_overlap": {
                "score": sector_score,
                "trade_sector": trade_sector,
                "matched_committee": matched_committee,
            },
            "trade_direction": {
                "score": direction_score,
                "transaction_type": t_type,
                "reason": alignment_reason,
            },
            "trade_size": {
                "score": size_score,
                "estimated_amount": estimated_amt,
            },
        }

        return {
            "trade_id": trade_dict.get("id"),
            "pattern_score": int(round(total_score)),
            "factors": factors,
        }

    def batch_detect(
        self,
        trades: List[Union[Dict[str, Any], Any]],
        members: List[Union[Dict[str, Any], Any]],
        votes: List[Union[Dict[str, Any], Any]],
    ) -> List[Tuple[Any, int, Dict[str, Any]]]:
        """Run anomaly detection across multiple trades.

        Args:
            trades: List of trade dicts or ORM objects.
            members: List of member dicts/objects or dict mapping member_id -> member data.
            votes: List of vote dicts/objects or dict mapping member_id -> votes.

        Returns:
            List of (trade_id, score, factors) tuples sorted by pattern_score descending.
        """
        # Map members by ID
        member_dict = {}
        if isinstance(members, list):
            for m in members:
                m_d = self._to_dict(m)
                m_id = m_d.get("id")
                if m_id:
                    member_dict[m_id] = m_d
        elif isinstance(members, dict):
            member_dict = members

        # Map votes by member ID
        votes_by_member: Dict[Any, List[Any]] = {}
        if isinstance(votes, list):
            for v in votes:
                v_d = self._to_dict(v)
                m_id = v_d.get("member_id")
                if m_id:
                    votes_by_member.setdefault(m_id, []).append(v)
        elif isinstance(votes, dict):
            votes_by_member = votes

        results = []
        for trade in trades:
            t_dict = self._to_dict(trade)
            t_id = t_dict.get("id")
            m_id = t_dict.get("member_id")

            m_data = member_dict.get(m_id, {})
            m_committees = m_data.get("committee_assignments", [])
            if isinstance(m_committees, str) and m_committees.startswith("["):
                try:
                    m_committees = json.loads(m_committees)
                except Exception:
                    m_committees = [m_committees]
            elif not m_committees and "member_committees" in m_data:
                m_committees = m_data["member_committees"]

            m_votes = votes_by_member.get(m_id, [])

            res = self.detect_timing_anomaly(trade, m_committees, m_votes)
            score = res["pattern_score"]
            factors = res["factors"]

            results.append((t_id, score, factors))

        # Sort by pattern score descending
        results.sort(key=lambda x: x[1], reverse=True)
        return results

    def generate_alert(
        self,
        trade: Union[Dict[str, Any], Any],
        score: int,
        factors: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Generate a structured Alert dictionary from trade and detection results.

        Args:
            trade: Trade dict or ORM object.
            score: Pattern score (0-100).
            factors: Factor dictionary from detect_timing_anomaly.

        Returns:
            Alert dictionary formatted for API responses and database persistence.
        """
        t_dict = self._to_dict(trade)
        trade_id = t_dict.get("id")
        member_id = t_dict.get("member_id")
        member_name = t_dict.get("member_name") or t_dict.get("name", "Member")
        ticker = t_dict.get("ticker", "N/A")

        sec_info = factors.get("sector_overlap", {})
        comm_matched = sec_info.get("matched_committee")
        trade_sector = sec_info.get("trade_sector")

        prox_info = factors.get("timing_proximity", {})
        min_days = prox_info.get("min_days_to_vote")

        summary_parts = [f"Pattern score {score}/100 for {ticker} trade."]
        if comm_matched:
            summary_parts.append(
                f"Sector '{trade_sector}' overlaps with committee '{comm_matched}'."
            )
        if min_days is not None:
            summary_parts.append(
                f"Executed {min_days} day(s) from key committee vote/hearing."
            )

        description = " ".join(summary_parts)

        return {
            "alert_type": "timing_anomaly",
            "member_id": member_id,
            "member_name": member_name,
            "trade_id": trade_id,
            "ticker": ticker,
            "pattern_score": score,
            "description": description,
            "factors": factors,
            "created_at": datetime.utcnow().isoformat(),
        }
