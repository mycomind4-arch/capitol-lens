"""Committee exposure analyzer and portfolio correlation engine.

Calculates portfolio sector exposure percentages for congressional members and checks for
overlaps between their traded stock portfolio and assigned committee jurisdictions.
"""

import json
import logging
from typing import Any, Dict, List, Optional, Union

from app.market_data.yfinance_client import map_sector

logger = logging.getLogger(__name__)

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


class CommitteeAnalyzer:
    """Analyzer for evaluating committee jurisdiction overlap with stock holdings."""

    def __init__(self):
        """Initialize CommitteeAnalyzer."""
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
            "sector",
            "company_sector",
            "name",
        ]:
            if hasattr(obj, attr):
                res[attr] = getattr(obj, attr)
        return res

    def _get_trade_amount(self, trade_dict: Dict[str, Any]) -> float:
        """Estimate numeric dollar value for trade weighting."""
        low = trade_dict.get("amount_low")
        high = trade_dict.get("amount_high")
        if low is not None and high is not None:
            return float((low + high) / 2)
        if low is not None:
            return float(low)
        if high is not None:
            return float(high)

        amt_str = str(trade_dict.get("amount", trade_dict.get("value", "")))
        if "$1,000,001" in amt_str or "1M" in amt_str:
            return 1000000.0
        if "$250,001" in amt_str:
            return 375000.0
        if "$100,001" in amt_str:
            return 175000.0
        if "$50,001" in amt_str:
            return 75000.0
        if "$15,001" in amt_str:
            return 32500.0

        return 10000.0

    def calculate_portfolio_exposure(
        self, trades: List[Union[Dict[str, Any], Any]]
    ) -> Dict[str, float]:
        """Given a list of trades for a member, calculate sector exposure percentages.

        Args:
            trades: List of trade dicts or ORM objects.

        Returns:
            Dict mapping sector names to percentage exposure values, e.g.:
            {'Defense': 42.0, 'Energy': 25.0, 'Healthcare': 18.0, 'Technology': 15.0}
        """
        if not trades:
            return {}

        sector_totals: Dict[str, float] = {}
        total_portfolio_value = 0.0

        for t in trades:
            t_dict = self._to_dict(t)
            raw_sec = (
                t_dict.get("company_sector")
                or t_dict.get("sector")
                or t_dict.get("company_name")
            )
            mapped_sec = map_sector(raw_sec)

            val = self._get_trade_amount(t_dict)
            sector_totals[mapped_sec] = sector_totals.get(mapped_sec, 0.0) + val
            total_portfolio_value += val

        if total_portfolio_value <= 0:
            # Fallback to trade counts if total value is 0
            for t in trades:
                t_dict = self._to_dict(t)
                mapped_sec = map_sector(
                    t_dict.get("company_sector") or t_dict.get("sector")
                )
                sector_totals[mapped_sec] = sector_totals.get(mapped_sec, 0.0) + 1.0
                total_portfolio_value += 1.0

        exposure: Dict[str, float] = {}
        for sector, total_val in sector_totals.items():
            pct = (total_val / total_portfolio_value) * 100
            exposure[sector] = round(pct, 1)

        # Sort by percentage descending
        sorted_exposure = dict(
            sorted(exposure.items(), key=lambda item: item[1], reverse=True)
        )
        return sorted_exposure

    def committee_sector_overlap(
        self,
        member_committees: List[Union[str, Dict[str, Any], Any]],
        portfolio_exposure: Dict[str, float],
    ) -> Dict[str, Any]:
        """Check if member's committee assignments overlap with their portfolio sectors.

        Args:
            member_committees: List of committee names or committee objects/dicts.
            portfolio_exposure: Sector exposure percentage dict from calculate_portfolio_exposure.

        Returns:
            Dict containing committee_sectors, overlapping_sectors, conflicts,
            overlap_percentage, and overall conflict_score.
        """
        # Parse committee names
        committee_names: List[str] = []
        for c in member_committees:
            if isinstance(c, str):
                if c.startswith("["):
                    try:
                        committee_names.extend(json.loads(c))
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

        # Map member committees to sectors
        committee_to_sectors: Dict[str, List[str]] = {}
        mapped_committee_sectors: set = set()

        for comm in committee_names:
            comm_clean = comm.strip()
            sectors = []
            for comm_key, target_sec in COMMITTEE_SECTOR_MAP.items():
                if comm_key.lower() in comm_clean.lower():
                    sectors.append(target_sec)
                    mapped_committee_sectors.add(target_sec)

            if not sectors:
                # Default generic fallback check
                sec = map_sector(comm_clean)
                if sec != "Other":
                    sectors.append(sec)
                    mapped_committee_sectors.add(sec)

            committee_to_sectors[comm_clean] = sectors

        # Find overlaps with portfolio
        overlapping_sectors = []
        conflicts = []
        total_overlap_pct = 0.0

        for sector, pct in portfolio_exposure.items():
            if sector in mapped_committee_sectors:
                overlapping_sectors.append(sector)
                total_overlap_pct += pct

                matching_comms = [
                    comm
                    for comm, secs in committee_to_sectors.items()
                    if sector in secs
                ]

                conflicts.append(
                    {
                        "sector": sector,
                        "exposure_percentage": pct,
                        "matching_committees": matching_comms,
                    }
                )

        # Conflict score scale 0-100 based on overlap percentage and sector weight
        conflict_score = min(100, int(round(total_overlap_pct * 1.2)))

        return {
            "committee_names": committee_names,
            "committee_sectors": list(mapped_committee_sectors),
            "overlapping_sectors": overlapping_sectors,
            "overlap_percentage": round(total_overlap_pct, 1),
            "conflicts": conflicts,
            "conflict_score": conflict_score,
        }

    def generate_exposure_report(
        self,
        trades: List[Union[Dict[str, Any], Any]],
        committees: List[Union[str, Dict[str, Any], Any]],
    ) -> Dict[str, Any]:
        """Combine portfolio exposure calculation and committee overlap into a report.

        Args:
            trades: List of trade dicts or ORM objects.
            committees: List of committee assignments.

        Returns:
            Full exposure report dict.
        """
        exposure = self.calculate_portfolio_exposure(trades)
        overlap = self.committee_sector_overlap(committees, exposure)

        total_trades = len(trades)
        overlap_pct = overlap["overlap_percentage"]
        overlapping_secs = overlap["overlapping_sectors"]

        if overlapping_secs:
            summary = (
                f"Member has {total_trades} trade(s) with {overlap_pct}% portfolio exposure "
                f"in sectors overseen by assigned committees ({', '.join(overlapping_secs)})."
            )
        else:
            summary = (
                f"Member has {total_trades} trade(s). No direct overlap found between portfolio sectors "
                f"and assigned committee jurisdictions."
            )

        return {
            "total_trades": total_trades,
            "portfolio_exposure": exposure,
            "committee_assignments": overlap["committee_names"],
            "committee_sectors": overlap["committee_sectors"],
            "overlapping_sectors": overlapping_secs,
            "committee_portfolio_percentage": overlap_pct,
            "conflict_score": overlap["conflict_score"],
            "conflicts": overlap["conflicts"],
            "summary": summary,
        }
