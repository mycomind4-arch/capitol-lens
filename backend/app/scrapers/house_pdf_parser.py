"""Experimental House PTR PDF parser.

Review-only: extracts candidates from official House PDFs and does not write
records to the database. Human review is required before any publication.
"""
from __future__ import annotations

import io
import re
from pathlib import Path
from typing import Any

from pypdf import PdfReader

ROW_RE = re.compile(
    r"(?P<kind>[A-Z][A-Za-z ]{0,18}?)(?:\s*\(partial\))?\s+"
    r"(?P<txdate>\d{2}/\d{2}/\d{4})\s+"
    r"(?P<notice>\d{2}/\d{2}/\d{4})\s+"
    r"(?P<amount>\$[\d,]+\s*(?:-|–|—)\s*\$[\d,]+|Over\s+\$[\d,]+)",
    re.IGNORECASE,
)
TICKER_RE = re.compile(r"\(([A-Z][A-Z0-9.]{0,5})\)")


def _amount_range(value: str) -> tuple[int | None, int | None]:
    nums = [int(x.replace(",", "")) for x in re.findall(r"\$([\d,]+)", value)]
    if len(nums) >= 2:
        return nums[0], nums[1]
    if len(nums) == 1 and value.lower().startswith("over"):
        return nums[0] + 1, None
    return (nums[0], nums[0]) if nums else (None, None)


def _asset_before(anchor_start: int, previous_end: int, text: str) -> str:
    segment = text[previous_end:anchor_start]
    lines = [re.sub(r"\s+", " ", line).strip()
             for line in segment.splitlines() if line.strip()]

    # Exclude narrative note text listing other securities.
    sold_lines = [i for i, line in enumerate(lines) if "sold @" in line.lower()]
    if sold_lines:
        lines = lines[sold_lines[-1] + 1:]
    else:
        lines = [line for line in lines if not re.search(
            r"Name:|Status:|State/District:|ID Owner Asset|Transaction|"
            r"Notification|Amount Cap|Gains", line, re.I
        )]

    # The asset type marker ends the asset name. Keep wrapped name lines.
    markers = [i for i, line in enumerate(lines)
               if re.search(r"\[(?:ST|OT|OP|OL|OS|GS)\]$", line)]
    if markers:
        end = markers[-1]
        lines = lines[max(0, end - 2):end + 1]
    else:
        lines = lines[-3:]

    # Ownership metadata belongs to the next row, not the asset description.
    lines = [line for line in lines if not re.match(r"^(?:F\s+S:|S\s+O:|L:|D:)\s*", line, re.I)]
    asset = " ".join(lines).strip()
    asset = re.sub(r"^Date\s+\$200\?\s*", "", asset, flags=re.I)
    return re.sub(r"^\$200\?\s*", "", asset).strip()


def parse_house_ptr_pdf(source: str | bytes | Path) -> list[dict[str, Any]]:
    """Extract candidate rows from a digitally-readable House PTR PDF."""
    reader = PdfReader(io.BytesIO(source)) if isinstance(source, bytes) else PdfReader(str(source))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    # Some House PDFs encode table columns with embedded NUL characters.
    text = text.replace("\x00", "")

    name_match = re.search(r"Name:\s*(?:Hon\.\s*)?([^\n]+)", text)
    member_name = name_match.group(1).strip() if name_match else None
    filing_match = re.search(r"Filing ID\s*#?\s*(\d+)", text)
    filing_id = filing_match.group(1) if filing_match else None

    rows: list[dict[str, Any]] = []
    previous_end = 0
    seen: set[tuple[str, str, str, str]] = set()

    for match in ROW_RE.finditer(text):
        asset = _asset_before(match.start(), previous_end, text)
        previous_end = match.end()
        if not asset or len(asset) < 3:
            continue

        ticker_match = TICKER_RE.search(asset)
        ticker = ticker_match.group(1) if ticker_match else None
        if not ticker:
            fallback = re.search(
                r"(?:NYSEARCA:\s*|\s)([A-Z]{1,5})\s+\[(?:ST|OT|OP|OL|OS)\]$",
                asset,
            )
            ticker = fallback.group(1) if fallback else None

        amount_text = " ".join(match.group("amount").split())
        amount_low, amount_high = _amount_range(amount_text)
        transaction_type = match.group("kind").strip()
        key = (asset, match.group("txdate"), transaction_type, amount_text)
        if key in seen:
            continue
        seen.add(key)

        rows.append({
            "member_name": member_name,
            "filing_id": filing_id,
            "asset": asset,
            "ticker": ticker,
            "transaction_type": transaction_type,
            "transaction_date": match.group("txdate"),
            "notification_date": match.group("notice"),
            "amount_range": amount_text,
            "amount_min": amount_low,
            "amount_max": amount_high,
            "source": "house_disclosures",
            "review_required": True,
        })

    return rows
