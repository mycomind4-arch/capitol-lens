"""Senate Financial Disclosure Scraper for CapitolLens.

Scrapes Periodic Transaction Reports (PTRs) and financial disclosures from the
U.S. Senate Electronic Financial Disclosure (EFD) system (https://efdsearch.senate.gov/search/).

Note on Senate Anti-Scraping & Sessions:
    The Senate EFD system requires establishing an active session by visiting the home/landing page,
    extracting a CSRF token (`csrftoken` cookie / `csrfmiddlewaretoken`), and submitting an explicit
    prohibition agreement acceptance before search endpoints will return data.
    This class manages session initialization, cookie acquisition, and CSRF token propagation.
"""

from datetime import datetime
import logging
import re
from typing import Any, Dict, List, Optional, Tuple, Union
from bs4 import BeautifulSoup
import httpx

from app.scrapers.house_disclosures import parse_amount_range, parse_date

logger = logging.getLogger(__name__)

SENATE_BASE_URL = "https://efdsearch.senate.gov"
SENATE_SEARCH_LANDING = f"{SENATE_BASE_URL}/search/"
SENATE_AGREEMENT_URL = f"{SENATE_BASE_URL}/search/accept/"
SENATE_DATA_URL = f"{SENATE_BASE_URL}/search/report/data/"


class SenateDisclosureScraper:
    """Scraper for U.S. Senate Financial Disclosures."""

    def __init__(self, timeout: float = 30.0):
        self.base_url = SENATE_BASE_URL
        self.timeout = timeout
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "Referer": SENATE_SEARCH_LANDING,
            "X-Requested-With": "XMLHttpRequest",
        }
        self._session: Optional[httpx.Client] = None
        self._csrf_token: Optional[str] = None

    def _init_session(self) -> httpx.Client:
        """Initialize session, accept prohibition terms, and obtain CSRF token.

        Returns:
            Configured httpx.Client instance with valid session cookies and headers.
        """
        client = httpx.Client(timeout=self.timeout, follow_redirects=True, headers=self.headers)
        try:
            response = client.get(SENATE_SEARCH_LANDING)
            csrf_token = client.cookies.get("csrftoken")

            if not csrf_token:
                soup = BeautifulSoup(response.text, "html.parser")
                token_input = soup.find("input", {"name": "csrfmiddlewaretoken"})
                if token_input:
                    csrf_token = token_input.get("value")

            self._csrf_token = csrf_token

            payload = {
                "prohibition_agreement": "1",
                "csrfmiddlewaretoken": csrf_token or "",
            }
            client.post(
                SENATE_AGREEMENT_URL,
                data=payload,
                headers={"Referer": SENATE_SEARCH_LANDING, "X-CSRFToken": csrf_token or ""},
            )

            logger.info("Successfully initialized Senate EFD scraper session")
        except Exception as exc:
            logger.warning("Error during Senate session initialization: %s", exc)

        return client

    def get_session(self) -> httpx.Client:
        """Get or initialize the active httpx session."""
        if self._session is None or self._session.is_closed:
            self._session = self._init_session()
        return self._session

    def search_disclosures(
        self,
        name: Optional[str] = None,
        date_start: Optional[str] = None,
        date_end: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Search Senate disclosure database.

        Args:
            name: Senator / filer name filter (e.g., 'Tuberville').
            date_start: Start date filter.
            date_end: End date filter.

        Returns:
            List of report records matching the query.
        """
        client = self.get_session()
        results = []

        headers = dict(self.headers)
        if self._csrf_token:
            headers["X-CSRFToken"] = self._csrf_token

        payload = {
            "draw": 1,
            "start": 0,
            "length": 100,
            "report_types": "[11]",
            "filer_types": "[]",
            "submitted_start_date": parse_date(date_start) or "",
            "submitted_end_date": parse_date(date_end) or "",
            "candidate_state": "",
            "senator_state": "",
            "office_id": "",
            "first_name": "",
            "last_name": name or "",
        }

        try:
            response = client.post(SENATE_DATA_URL, data=payload, headers=headers)
            if response.status_code == 200:
                data = response.json()
                raw_data = data.get("data", [])

                for row in raw_data:
                    if len(row) >= 5:
                        first_name = row[0]
                        last_name = row[1]
                        full_name = f"{first_name} {last_name}".strip()
                        office = row[2]
                        report_title = row[3]
                        filed_date = parse_date(row[4])

                        link_html = row[5] if len(row) > 5 else ""
                        soup = BeautifulSoup(link_html, "html.parser")
                        link_tag = soup.find("a", href=True)
                        report_url = (
                            f"{self.base_url}{link_tag['href']}" if link_tag else None
                        )

                        record = {
                            "filer_name": full_name,
                            "first_name": first_name,
                            "last_name": last_name,
                            "office": office,
                            "report_title": report_title,
                            "filing_date": filed_date,
                            "report_url": report_url,
                            "chamber": "senate",
                            "source": "senate_disclosures",
                        }

                        if name and name.lower() not in full_name.lower():
                            continue

                        results.append(record)
            else:
                logger.warning("Senate search API returned HTTP %d", response.status_code)

        except Exception as exc:
            logger.error("Error searching Senate disclosures: %s", exc)

        logger.info("Found %d Senate disclosure records", len(results))
        return results

    def parse_disclosure(self, html: str) -> List[Dict[str, Any]]:
        """Parse trade details from a Senate disclosure filing HTML page.

        Extracts trade info (member/owner, transaction date, asset, ticker,
        transaction type, amount range) from report tables.

        Args:
            html: HTML string of the Senate filing detail page.

        Returns:
            List of trade dictionaries parsed from the filing.
        """
        soup = BeautifulSoup(html, "html.parser")
        trades = []

        tables = soup.find_all("table", class_=lambda c: c and "table" in c)
        if not tables:
            tables = soup.find_all("table")

        for table in tables:
            rows = table.find_all("tr")
            if not rows:
                continue

            header_text = rows[0].get_text(" ", strip=True).lower()
            if not ("transaction" in header_text or "asset" in header_text or "ticker" in header_text):
                continue

            for row in rows[1:]:
                cols = row.find_all(["td", "th"])
                if len(cols) < 5:
                    continue

                col_texts = [c.get_text(strip=True) for c in cols]

                tx_date = None
                owner = ""
                ticker = None
                asset_name = ""
                tx_type = ""
                amount_text = ""

                if len(cols) >= 8:
                    tx_date = parse_date(col_texts[1])
                    owner = col_texts[2]
                    ticker = col_texts[3] if col_texts[3] != "--" else None
                    asset_name = col_texts[4]
                    tx_type = col_texts[6]
                    amount_text = col_texts[7]
                else:
                    raw_text = " ".join(col_texts)
                    ticker_match = re.search(r"[\(\[]([A-Z]{1,5})[\)\]]", raw_text)
                    if ticker_match:
                        ticker = ticker_match.group(1)
                    asset_name = raw_text

                if not ticker and asset_name:
                    ticker_match = re.search(r"[\(\[]([A-Z]{1,5})[\)\]]", asset_name)
                    if ticker_match:
                        ticker = ticker_match.group(1)

                amount_min, amount_max = parse_amount_range(amount_text)

                trades.append(
                    {
                        "transaction_date": tx_date,
                        "owner": owner,
                        "ticker": ticker,
                        "asset_name": asset_name,
                        "transaction_type": tx_type,
                        "amount_range": amount_text,
                        "amount_min": amount_min,
                        "amount_max": amount_max,
                        "chamber": "senate",
                        "source": "senate_disclosures",
                    }
                )

        logger.info("Parsed %d trades from Senate disclosure filing HTML", len(trades))
        return trades

    def scrape_recent_filings(self, max_results: int = 100) -> List[Dict[str, Any]]:
        """Scrape recent Senate periodic transaction filings.

        Args:
            max_results: Maximum number of recent filings to return.

        Returns:
            List of recent filing records.
        """
        records = self.search_disclosures()
        logger.info("Scraped %d recent Senate filings", min(len(records), max_results))
        return records[:max_results]

    def close(self):
        """Close open httpx session."""
        if self._session and not self._session.is_closed:
            self._session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
