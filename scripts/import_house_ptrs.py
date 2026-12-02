"""Import House PTR PDF candidates into a private review queue.

No Trade rows are created. Every parsed row remains pending human review.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import logging
import os
import zipfile
from datetime import date, datetime, timedelta
from urllib.parse import urljoin

import httpx

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys
sys.path.insert(0, os.path.join(REPO_ROOT, "backend"))

from app.database import Base, SessionLocal, engine
from app.models import DisclosureCandidate
from app.scrapers.house_pdf_parser import parse_house_ptr_pdf

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("house-ptr-import")

INDEX_URL = "https://disclosures-clerk.house.gov/public_disc/financial-pdfs/{year}FD.zip"
PDF_URL = "https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/{year}/{doc_id}.pdf"
HEADERS = {"User-Agent": "CapitolLens personal research tool"}


def run_import(year: int, lookback_days: int, limit: int, dry_run: bool = False) -> dict:
    cutoff = date.today() - timedelta(days=lookback_days)
    with httpx.Client(timeout=45, follow_redirects=True, headers=HEADERS) as client:
        response = client.get(INDEX_URL.format(year=year))
        response.raise_for_status()
        archive = zipfile.ZipFile(io.BytesIO(response.content))
        txt_name = next((n for n in archive.namelist() if n.lower().endswith(".txt")), None)
        if not txt_name:
            raise RuntimeError(f"No tab-delimited index found in {year} archive")
        lines = archive.read(txt_name).decode("latin-1").splitlines()

        filings = []
        for line in lines[1:]:
            fields = line.split("\t")
            if len(fields) < 9:
                continue
            prefix, last, first, suffix, filing_type, state_dst, filing_year, filed, doc_id = fields[:9]
            if filing_type.strip().upper() != "P":
                continue
            try:
                filed_date = datetime.strptime(filed.strip(), "%m/%d/%Y").date()
            except ValueError:
                continue
            if filed_date < cutoff:
                continue
            name = " ".join(x for x in [prefix.strip(), first.strip(), last.strip(), suffix.strip()] if x)
            filings.append({"doc_id": doc_id.strip(), "name": name, "filed_date": filed_date})

        filings.sort(key=lambda x: (x["filed_date"], x["doc_id"]), reverse=True)
        filings = filings[:limit]
        log.info("Found %d House PTR index entries since %s", len(filings), cutoff)

        Base.metadata.create_all(bind=engine)
        db = SessionLocal()
        downloaded = parsed = inserted = duplicates = errors = 0
        try:
            for filing in filings:
                url = PDF_URL.format(year=year, doc_id=filing["doc_id"])
                try:
                    pdf_response = client.get(url)
                    pdf_response.raise_for_status()
                    downloaded += 1
                    rows = parse_house_ptr_pdf(pdf_response.content)
                    parsed += len(rows)
                    for row in rows:
                        # Stable idempotency key: one filing + normalized candidate content.
                        canonical = "|".join(str(row.get(k) or "") for k in (
                            "asset", "transaction_type", "transaction_date",
                            "notification_date", "amount_range"
                        ))
                        key = hashlib.sha256(f"house|{filing['doc_id']}|{canonical}".encode()).hexdigest()
                        exists = db.query(DisclosureCandidate.id).filter(
                            DisclosureCandidate.source_key == key
                        ).first()
                        if exists:
                            duplicates += 1
                            continue
                        payload = dict(row)
                        payload.update({
                            "filing_year": year,
                            "filing_date": filing["filed_date"].isoformat(),
                            "source_url": url,
                            "review_required": True,
                        })
                        candidate = DisclosureCandidate(
                            source_key=key,
                            chamber="house",
                            filing_id=filing["doc_id"],
                            member_name=row.get("member_name") or filing["name"],
                            filing_date=filing["filed_date"],
                            source_url=url,
                            payload=payload,
                            review_status="pending_review",
                        )
                        if not dry_run:
                            db.add(candidate)
                            inserted += 1
                    if not dry_run:
                        db.commit()
                    log.info("Filing %s (%s): %d candidate rows", filing["doc_id"], filing["name"], len(rows))
                except Exception as exc:
                    db.rollback()
                    errors += 1
                    log.warning("Skipping filing %s: %s", filing["doc_id"], exc)
        finally:
            db.close()

    result = {
        "filings_found": len(filings),
        "pdfs_downloaded": downloaded,
        "candidate_rows_parsed": parsed,
        "candidates_inserted": inserted if not dry_run else 0,
        "duplicates_skipped": duplicates,
        "filing_errors": errors,
        "dry_run": dry_run,
    }
    log.info("Import summary: %s", result)
    return result


def main():
    parser = argparse.ArgumentParser(description="Collect House PTR candidates for private review")
    parser.add_argument("--year", type=int, default=date.today().year)
    parser.add_argument("--lookback-days", type=int, default=30)
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    run_import(args.year, args.lookback_days, args.limit, args.dry_run)


if __name__ == "__main__":
    main()
