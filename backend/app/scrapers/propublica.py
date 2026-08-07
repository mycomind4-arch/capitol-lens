"""ProPublica Congress API Client for CapitolLens.

Provides access to Congressional members, voting history, and bill details
from the ProPublica Congress API (https://api.propublica.org/congress/v1/).
"""

import logging
import os
from typing import Any, Dict, List, Optional, Union
import httpx

logger = logging.getLogger(__name__)

BASE_URL = "https://api.propublica.org/congress/v1"
DEFAULT_API_KEY = "PROPUBLICA_API_KEY_PLACEHOLDER"


def normalize_member(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize a raw ProPublica member object to standard Member schema.

    Args:
        raw: Raw dictionary representation of a member from ProPublica API.

    Returns:
        Standardized member dictionary.
    """
    first_name = raw.get("first_name", "") or ""
    last_name = raw.get("last_name", "") or ""
    middle_name = raw.get("middle_name", "") or ""
    full_name = f"{first_name} {middle_name} {last_name}".replace("  ", " ").strip()

    chamber = raw.get("chamber", "").lower() if raw.get("chamber") else ""

    return {
        "bio_id": raw.get("id") or raw.get("bio_id"),
        "first_name": first_name,
        "middle_name": middle_name,
        "last_name": last_name,
        "full_name": full_name,
        "party": raw.get("party"),
        "state": raw.get("state"),
        "chamber": chamber,
        "district": raw.get("district"),
        "title": raw.get("title"),
        "leadership_role": raw.get("leadership_role"),
        "twitter_account": raw.get("twitter_account"),
        "facebook_account": raw.get("facebook_account"),
        "youtube_account": raw.get("youtube_account"),
        "url": raw.get("url"),
        "rss_url": raw.get("rss_url"),
        "in_office": raw.get("in_office"),
        "dw_nominate": raw.get("dw_nominate"),
        "next_election": raw.get("next_election"),
        "total_votes": raw.get("total_votes"),
        "missed_votes": raw.get("missed_votes"),
        "total_present": raw.get("total_present"),
        "votes_with_party_pct": raw.get("votes_with_party_pct"),
        "missed_votes_pct": raw.get("missed_votes_pct"),
    }


class ProPublicaClient:
    """Client for the ProPublica Congress API."""

    def __init__(self, api_key: Optional[str] = None, timeout: float = 30.0):
        """Initialize ProPublica API client.

        Args:
            api_key: ProPublica API key. If not provided, reads from PROPUBLICA_API_KEY env var.
            timeout: Request timeout in seconds.
        """
        self.api_key = api_key or os.environ.get("PROPUBLICA_API_KEY", DEFAULT_API_KEY)
        self.base_url = BASE_URL
        self.timeout = timeout
        self.headers = {
            "X-API-Key": self.api_key,
            "Accept": "application/json",
            "User-Agent": "CapitolLens/1.0",
        }

    def _get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Internal helper to execute GET requests against ProPublica API."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(url, headers=self.headers, params=params)
                response.raise_for_status()
                data = response.json()
                if data.get("status") != "OK":
                    logger.warning("ProPublica API returned non-OK status: %s", data.get("status"))
                return data
        except httpx.HTTPStatusError as exc:
            logger.error("HTTP error calling ProPublica API %s: %s", url, exc)
            return {}
        except httpx.RequestError as exc:
            logger.error("Network error calling ProPublica API %s: %s", url, exc)
            return {}
        except Exception as exc:
            logger.error("Unexpected error calling ProPublica API %s: %s", url, exc)
            return {}

    def get_members(
        self, chamber: str = "house", congress: Union[int, str] = 118
    ) -> List[Dict[str, Any]]:
        """Get members of a given chamber and congress.

        Args:
            chamber: 'house' or 'senate'
            congress: Congress number (e.g., 118)

        Returns:
            List of normalized member dictionaries.
        """
        chamber_clean = chamber.lower()
        endpoint = f"{congress}/{chamber_clean}/members.json"
        data = self._get(endpoint)

        results = data.get("results", [])
        if not results:
            logger.warning("No member results found for %s congress %s", chamber_clean, congress)
            return []

        members_raw = results[0].get("members", [])
        normalized = []
        for m in members_raw:
            m_copy = dict(m)
            m_copy.setdefault("chamber", chamber_clean)
            normalized.append(normalize_member(m_copy))

        logger.info("Retrieved %d members for %s (%s)", len(normalized), chamber_clean, congress)
        return normalized

    def get_member_votes(
        self, member_id: str, congress: Optional[Union[int, str]] = None
    ) -> List[Dict[str, Any]]:
        """Get recent voting history for a member.

        Args:
            member_id: Bioguide ID of the member (e.g. 'A000370')
            congress: Optional congress number filter

        Returns:
            List of vote dictionaries.
        """
        endpoint = f"members/{member_id}/votes.json"
        data = self._get(endpoint)

        results = data.get("results", [])
        if not results:
            logger.warning("No vote results found for member %s", member_id)
            return []

        votes = results[0].get("votes", [])
        if congress:
            votes = [v for v in votes if str(v.get("congress")) == str(congress)]

        logger.info("Retrieved %d votes for member %s", len(votes), member_id)
        return votes

    def get_bills(
        self, chamber: str = "house", congress: Union[int, str] = 118, bill_type: str = "introduced"
    ) -> List[Dict[str, Any]]:
        """Get bills for a chamber, congress, and type.

        Args:
            chamber: 'house', 'senate', or 'both'
            congress: Congress number (e.g., 118)
            bill_type: Type of bills ('introduced', 'updated', 'passed', 'major', 'active')

        Returns:
            List of bill dictionaries.
        """
        chamber_clean = chamber.lower()
        endpoint = f"{congress}/{chamber_clean}/bills/{bill_type}.json"
        data = self._get(endpoint)

        results = data.get("results", [])
        if not results:
            logger.warning("No bill results found for %s %s (%s)", chamber_clean, bill_type, congress)
            return []

        bills = results[0].get("bills", [])
        logger.info("Retrieved %d bills for %s %s (%s)", len(bills), chamber_clean, bill_type, congress)
        return bills
