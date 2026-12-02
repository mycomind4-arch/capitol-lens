"""CapitolLens data collection runner.

Current verified capability:
- Imports congressional member profiles from the ProPublica Congress API into
  the database, updating existing profiles by bioguide ID where possible.
- Checks House and Senate disclosure search endpoints and reports discovered
  filings. Filing metadata and PTR transaction rows are NOT yet persisted:
  the existing scrapers do not yet parse filing documents into normalized
  Trade records.

Usage:
    PROPUBLICA_API_KEY=... python scripts/run_scraper.py --source propublica
    python scripts/run_scraper.py --source house
    python scripts/run_scraper.py --source senate
    python scripts/run_scraper.py --source all

For production, configure DATABASE_URL to a persistent PostgreSQL database.
"""

import argparse
import logging
import os
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("capitol-lens-scraper")

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "backend"))

from app.database import Base, SessionLocal, engine
from app.models import Member


def import_propublica_members(db):
    """Fetch current-congress member profiles and upsert by bioguide ID."""
    api_key = os.environ.get("PROPUBLICA_API_KEY", "").strip()
    if not api_key or api_key == "PROPUBLICA_API_KEY_PLACEHOLDER":
        raise RuntimeError(
            "PROPUBLICA_API_KEY is required for member imports. "
            "No sample or fabricated records will be inserted."
        )

    from app.scrapers.propublica import ProPublicaClient

    client = ProPublicaClient(api_key=api_key)
    congress = os.environ.get("CONGRESS_NUMBER", "119")
    imported = 0
    updated = 0

    try:
        for chamber in ("senate", "house"):
            records = client.get_members(chamber=chamber, congress=congress)
            logger.info("Received %d %s member records", len(records), chamber)

            for record in records:
                bio_id = record.get("bio_id")
                name = record.get("full_name") or " ".join(
                    part for part in (
                        record.get("first_name"),
                        record.get("middle_name"),
                        record.get("last_name"),
                    ) if part
                ).strip()
                if not name:
                    logger.warning("Skipping member without a usable name: %r", record)
                    continue

                member = db.query(Member).filter(Member.bio_id == bio_id).first() if bio_id else None
                if member is None and not bio_id:
                    member = (
                        db.query(Member)
                        .filter(
                            Member.name == name,
                            Member.chamber == chamber,
                            Member.state == record.get("state"),
                        )
                        .first()
                    )

                values = {
                    "name": name,
                    "party": record.get("party"),
                    "state": record.get("state"),
                    "chamber": chamber,
                    "bio_id": bio_id,
                }
                if member:
                    for key, value in values.items():
                        if value is not None:
                            setattr(member, key, value)
                    updated += 1
                else:
                    db.add(Member(**values))
                    imported += 1

            db.commit()
    except Exception:
        db.rollback()
        raise

    logger.info(
        "Member import complete: %d inserted, %d updated; congress=%s",
        imported,
        updated,
        congress,
    )
    return {"inserted": imported, "updated": updated}


def inspect_house_filings():
    """Check House PTR search; current parser returns filing metadata only."""
    from app.scrapers.house_disclosures import HouseDisclosureScraper

    records = HouseDisclosureScraper().scrape_recent_ptrs(max_results=50)
    logger.info(
        "House search found %d PTR filing records. "
        "They are not Trade rows yet; document parsing and persistence remain TODO.",
        len(records),
    )
    return len(records)


def inspect_senate_filings():
    """Check Senate PTR search; current parser returns filing metadata only."""
    from app.scrapers.senate_disclosures import SenateDisclosureScraper

    scraper = SenateDisclosureScraper()
    try:
        records = scraper.scrape_recent_filings(max_results=50)
    finally:
        scraper.close()
    logger.info(
        "Senate search found %d filing records. "
        "They are not Trade rows yet; document parsing and persistence remain TODO.",
        len(records),
    )
    return len(records)


def main():
    parser = argparse.ArgumentParser(description="CapitolLens data collection runner")
    parser.add_argument(
        "--source",
        choices=["house", "senate", "propublica", "all"],
        default="all",
        help="Data source to check/import",
    )
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if args.source in ("propublica", "all"):
            import_propublica_members(db)
        if args.source in ("house", "all"):
            inspect_house_filings()
        if args.source in ("senate", "all"):
            inspect_senate_filings()
    finally:
        db.close()

    logger.info("Collection run finished.")


if __name__ == "__main__":
    main()
