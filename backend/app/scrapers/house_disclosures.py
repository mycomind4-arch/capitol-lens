"""House Financial Disclosure Scraper for CapitolLens.

Scrapes Periodic Transaction Reports (PTRs) and financial disclosures from the
U.S. House of Representatives Clerk disclosure site (https://disclosures-clerk.house.gov/).

Note on House Disclosures & PDFs:
    Many House PTR disclosures are submitted as scanned or electronic PDF documents.
    This module extracts index metadata and structured table rows from HTML pages.
    For full PDF document parsing, integration with OCR / PDF parsing tools (such as
    pdfplumber, pypdf, or Tesseract OCR) is recommended. A dedicated placeholder method
    `parse_pdf_disclosure` is provided for this extension.
"""

from datetime import datetime
import logging
import re
from typing import Any, Dict, List, Optional, Tuple, Union
from bs4 import BeautifulSoup
import httpx

logger = logging.getLogger(__name__)

HOUSE_DISCLOSURE_BASE = "https://disclosures-clerk.house.gov"
HOUSE_SEARCH_URL = f"{HOUSE_DISCLOSURE_BASE}/PublicDisclosure/FinancialSearch"
HOUSE_SEARCH_RESULTS_URL = f"{HOUSE_DISCLOSURE_BASE}/PublicDisclosure/FinancialSearch/SearchResults"


def parse_amount_range(amount_text: Optional[str]) -> Tuple[Optional[int], Optional[int]]:
    """Convert amount range strings into a tuple of min and max integer values.

    Examples:
        - "$1,001 - $15,000" -> (1001, 15000)
        - "$15,001 - $50,000" -> (15001, 50000)
        - "Over $50,000,000" -> (50000001, None)
        - "$50,000,000+" -> (50000000, None)
        - "$100,000" -> (100000, 100000)

    Args:
        amount_text: Raw string containing the financial amount or bracket range.

    Returns:
        Tuple of (min_amount, max_amount) integers, or (None, None) if invalid.
    """
    if not amount_text or not isinstance(amount_text, str):
        return (None, None)

    cleaned = amount_text.strip().replace("$", "").replace(",", "")
    cleaned = re.sub(r"[\u2013\u2014\u2015]", "-", cleaned)

    if "over" in cleaned.lower() or "+" in cleaned:
        nums = re.findall(r"\d+", cleaned)
        if nums:
            val = int(nums[0])
            if "over" in cleaned.lower():
                return (val + 1, None)
            return (val, None)

    nums = re.findall(r"\d+", cleaned)
    if not nums:
        return (None, None)

    if len(nums) == 1:
        val = int(nums[0])
        return (val, val)

    return (int(nums[0]), int(nums[1]))


def parse_date(date_str: Optional[str]) -> Optional[str]:
    """Parse various date formats into standard ISO string (YYYY-MM-DD).

    Args:
        date_str: Raw date string.

    Returns:
        ISO formatted date string or None if unparseable.
    """
    if not date_str or not isinstance(date_str, str):
        return None

    cleaned = date_str.strip()
    if not cleaned:
        return None

    formats = [
        "%m/%d/%Y",
        "%Y-%m-%d",
        "%b %d, %Y",
        "%B %d, %Y",
        "%d-%b-%Y",
        "%d-%B-%Y",
        "%m/%d/%y",
        "%Y/%m/%d",
        "%b %d %Y",
        "%B %d %Y",
        "%d %b %Y",
        "%d %B %Y",
    ]

    for fmt in formats:
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue

    return None


class HouseDisclosureScraper:
    """Scraper for House of Representatives financial disclosures."""

    def __init__(self, timeout: float = 30.0):
        self.base_url = HOUSE_DISCLOSURE_BASE
        self.search_url = HOUSE_SEARCH_URL
        self.timeout = timeout
        self.headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Referer": HOUSE_SEARCH_URL,
        }

    def search_disclosures(
        self,
        name: Optional[str] = None,
        date_start: Optional[str] = None,
        date_end: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Search the House disclosure database.

        Args:
            name: Member or filer name filter (e.g., 'Pelosi').
            date_start: Start date filter.
            date_end: End date filter.

        Returns:
            List of disclosure search result records.
        """
        payload = {
            "MemberName": name or "",
            "FilingYear": datetime.now().year,
            "State": "",
            "District": "",
        }

        records = []
        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
                response = client.post(
                    HOUSE_SEARCH_RESULTS_URL,
                    data=payload,
                    headers=self.headers,
                )
                if response.status_code != 200:
                    logger.warning("House search endpoint returned status %d", response.status_code)
                    response = client.get(self.search_url, headers=self.headers)

                soup = BeautifulSoup(response.text, "html.parser")
                table = soup.find("table", {"id": "search-results"}) or soup.find("table")

                if not table:
                    logger.info("No disclosure search result table found.")
                    return records

                rows = table.find_all("tr")
                for row in rows[1:]:
                    cols = row.find_all(["td", "th"])
                    if len(cols) < 3:
                        continue

                    filer = cols[0].get_text(strip=True)
                    office = cols[1].get_text(strip=True) if len(cols) > 1 else ""
                    year = cols[2].get_text(strip=True) if len(cols) > 2 else ""
                    report_type = cols[3].get_text(strip=True) if len(cols) > 3 else "PTR"

                    link_tag = row.find("a", href=True)
                    filing_url = (
                        f"{self.base_url}/{link_tag['href'].lstrip('/')}"
                        if link_tag
                        else None
                    )

                    record = {
                        "filer_name": filer,
                        "office": office,
                        "filing_year": year,
                        "report_type": report_type,
                        "filing_url": filing_url,
                        "chamber": "house",
                    }

                    if name and name.lower() not in filer.lower():
                        continue

                    records.append(record)

            logger.info("Found %d House disclosure search records", len(records))
        except Exception as exc:
            logger.error("Error searching House disclosures: %s", exc)

        return records

    def parse_ptr_record(self, record_html: Union[str, BeautifulSoup]) -> Dict[str, Any]:
        """Extract trade details from a Periodic Transaction Report HTML snippet or table row.

        Extracts member name, transaction date, asset description, ticker,
        transaction type, amount range, and filing date from a PTR record.

        Args:
            record_html: HTML string or BeautifulSoup element of a PTR record.

        Returns:
            Dictionary with parsed trade information.
        """
        if isinstance(record_html, str):
            soup = BeautifulSoup(record_html, "html.parser")
        else:
            soup = record_html

        cols = soup.find_all(["td", "th"])
        raw_text = soup.get_text(" ", strip=True)

        member_name = ""
        transaction_date = None
        asset = ""
        ticker = None
        transaction_type = "Unknown"
        amount_range = ""
        filing_date = None

        if len(cols) >= 5:
            member_name = cols[0].get_text(strip=True)
            asset = cols[1].get_text(strip=True)
            transaction_type = cols[2].get_text(strip=True)
            transaction_date = parse_date(cols[3].get_text(strip=True))
            amount_range = cols[4].get_text(strip=True)
            if len(cols) > 5:
                filing_date = parse_date(cols[5].get_text(strip=True))
        else:
            ticker_match = re.search(r"[\(\[]([A-Z]{1,5})[\)\]]", raw_text)
            if ticker_match:
                ticker = ticker_match.group(1)
            asset = raw_text

        if not ticker and asset:
            ticker_match = re.search(r"[\(\[]([A-Z]{1,5})[\)\]]", asset)
            if ticker_match:
                ticker = ticker_match.group(1)

        amount_min, amount_max = parse_amount_range(amount_range)

        return {
            "member_name": member_name,
            "asset": asset,
            "ticker": ticker,
            "transaction_type": transaction_type,
            "transaction_date": transaction_date,
            "filing_date": filing_date,
            "amount_range": amount_range,
            "amount_min": amount_min,
            "amount_max": amount_max,
            "chamber": "house",
            "source": "house_disclosures",
        }

    def scrape_recent_ptrs(self, max_results: int = 100) -> List[Dict[str, Any]]:
        """Scrape recent House Periodic Transaction Reports (PTRs).

        Args:
            max_results: Maximum number of PTR records to return.

        Returns:
            List of parsed PTR record dictionaries.
        """
        results = []
        search_records = self.search_disclosures()

        for record in search_records:
            if len(results) >= max_results:
                break

            report_type = record.get("report_type", "")
            if "PTR" in report_type or "Periodic" in report_type or not report_type:
                parsed = {
                    "member_name": record.get("filer_name"),
                    "office": record.get("office"),
                    "report_type": record.get("report_type"),
                    "filing_url": record.get("filing_url"),
                    "chamber": "house",
                    "source": "house_disclosures",
                }
                results.append(parsed)

        logger.info("Scraped %d recent House PTR records", len(results))
        return results[:max_results]

    def parse_pdf_disclosure(self, pdf_source: Union[str, bytes]) -> List[Dict[str, Any]]:
        """Placeholder for PDF disclosure parsing and OCR extraction.

        Many House disclosures are submitted as PDF files. In a production pipeline,
        this function receives PDF bytes or file path, uses tools like `pdfplumber`,
        `pypdf`, or OCR engines (e.g. Tesseract) to extract tables and text, and returns
        structured transaction records.

        Args:
            pdf_source: Path to PDF file or raw PDF bytes.

        Returns:
            List of parsed transaction dictionaries from the PDF.
        """
        logger.info("PDF disclosure parsing requested (placeholder).")
        return [
            {
                "note": "PDF parsing requires pdfplumber or OCR integration.",
                "member_name": None,
                "asset": None,
                "ticker": None,
                "transaction_type": None,
                "transaction_date": None,
                "amount_range": None,
                "amount_min": None,
                "amount_max": None,
            }
        ]
