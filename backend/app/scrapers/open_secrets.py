"""OpenSecrets API Client for CapitolLens.

Provides lobbying, campaign finance, and organizational summary data from
the OpenSecrets API (https://www.opensecrets.org/api/).
"""

import logging
import os
from typing import Any, Dict, List, Optional
import httpx

logger = logging.getLogger(__name__)

OPENSECRETS_BASE_URL = "https://www.opensecrets.org/api/"
DEFAULT_API_KEY = "OPENSECRETS_API_KEY_PLACEHOLDER"


class OpenSecretsClient:
    """Client for the OpenSecrets API."""

    def __init__(self, api_key: Optional[str] = None, timeout: float = 30.0):
        """Initialize OpenSecrets API client.

        Args:
            api_key: OpenSecrets API key. Defaults to OPENSECRETS_API_KEY env var.
            timeout: Request timeout in seconds.
        """
        self.api_key = api_key or os.environ.get("OPENSECRETS_API_KEY", DEFAULT_API_KEY)
        self.base_url = OPENSECRETS_BASE_URL
        self.timeout = timeout

    def _get(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Internal helper to call OpenSecrets API endpoints."""
        query_params = {
            "method": method,
            "apikey": self.api_key,
            "output": "json",
        }
        if params:
            query_params.update(params)

        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.get(self.base_url, params=query_params)
                response.raise_for_status()
                data = response.json()
                return data.get("response", {})
        except httpx.HTTPStatusError as exc:
            logger.error("HTTP error calling OpenSecrets API (%s): %s", method, exc)
            return {}
        except httpx.RequestError as exc:
            logger.error("Network error calling OpenSecrets API (%s): %s", method, exc)
            return {}
        except Exception as exc:
            logger.error("Unexpected error calling OpenSecrets API (%s): %s", method, exc)
            return {}

    def get_org_summary(self, org_name: str) -> Dict[str, Any]:
        """Get organization financial summary including total contributions and lobbying.

        Args:
            org_name: Name of the organization (e.g. 'Goldman Sachs' or ID 'D000000085').

        Returns:
            Normalized dictionary with organization financial summary.
        """
        org_id = org_name
        if not (org_name.startswith("D") and len(org_name) == 10):
            orgs_response = self._get("getOrgs", {"org": org_name})
            org_list = orgs_response.get("organization", [])
            if isinstance(org_list, dict):
                org_list = [org_list]

            if org_list:
                first_org = org_list[0].get("@attributes", {})
                org_id = first_org.get("orgid", org_name)
                org_name = first_org.get("orgname", org_name)

        summary_response = self._get("orgSummary", {"id": org_id})
        summary_attr = summary_response.get("organization", {}).get("@attributes", {})

        normalized = {
            "org_id": org_id,
            "org_name": summary_attr.get("orgname", org_name),
            "cycle": summary_attr.get("cycle"),
            "total_contributions": summary_attr.get("total"),
            "pac_contributions": summary_attr.get("pacs"),
            "individual_contributions": summary_attr.get("indivs"),
            "lobbying_spending": summary_attr.get("lobbying"),
            "soft_money": summary_attr.get("soft"),
            "tot527": summary_attr.get("tot527"),
            "source": "opensecrets",
        }

        logger.info("Retrieved org summary for %s (ID: %s)", org_name, org_id)
        return normalized

    def get_lobbying_summary(self, org_name: str) -> Dict[str, Any]:
        """Get lobbying spending and summary for an organization.

        Args:
            org_name: Name of the organization or CID/Org ID.

        Returns:
            Normalized dictionary containing lobbying spending data.
        """
        org_summary = self.get_org_summary(org_name)

        org_id = org_summary.get("org_id", org_name)
        lobbying_response = self._get("getLobbying", {"id": org_id})
        lobbying_attr = lobbying_response.get("lobbying", {}).get("@attributes", {})

        normalized = {
            "org_name": org_summary.get("org_name", org_name),
            "org_id": org_id,
            "year": lobbying_attr.get("year") or org_summary.get("cycle"),
            "total_spending": lobbying_attr.get("spending") or org_summary.get("lobbying_spending"),
            "lobbyists_count": lobbying_attr.get("num_lobbyists"),
            "subsidiaries": lobbying_attr.get("subsidiaries"),
            "raw_summary": org_summary,
            "source": "opensecrets",
        }

        logger.info("Retrieved lobbying summary for %s", org_name)
        return normalized

    def get_campaign_contributions(
        self, candidate_id: str, cycle: str = "2024"
    ) -> List[Dict[str, Any]]:
        """Get top campaign contributions for a candidate.

        Args:
            candidate_id: OpenSecrets candidate ID (CID, e.g. 'N00007360').
            cycle: Election cycle year (e.g., '2024').

        Returns:
            List of normalized top contributor dictionaries.
        """
        response = self._get("candContrib", {"cid": candidate_id, "cycle": cycle})
        contrib_data = response.get("contributors", {})
        contrib_list = contrib_data.get("contributor", [])

        if isinstance(contrib_list, dict):
            contrib_list = [contrib_list]

        normalized_list = []
        for item in contrib_list:
            attr = item.get("@attributes", {})
            normalized_list.append(
                {
                    "candidate_id": candidate_id,
                    "contributor_name": attr.get("org_name"),
                    "total_amount": attr.get("total"),
                    "pac_amount": attr.get("pacs"),
                    "individual_amount": attr.get("indivs"),
                    "cycle": cycle,
                    "source": "opensecrets",
                }
            )

        logger.info("Retrieved %d campaign contributions for candidate %s", len(normalized_list), candidate_id)
        return normalized_list
