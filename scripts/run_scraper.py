"""
Scraper runner script for CapitolLens.
Runs the various data scrapers and populates the database.

Usage:
    python run_scraper.py --source house
    python run_scraper.py --source senate
    python run_scraper.py --source propublica
    python run_scraper.py --source all
"""
import sys
import os
import argparse
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(name)s: %(message)s')
logger = logging.getLogger('capitol-lens-scraper')

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.database import engine, SessionLocal, Base


def run_house_scraper():
    """Scrape House periodic transaction reports."""
    from app.scrapers.house_disclosures import HouseDisclosureScraper
    scraper = HouseDisclosureScraper()
    logger.info("Scraping House PTRs...")
    try:
        records = scraper.scrape_recent_ptrs(max_results=50)
        logger.info(f"Found {len(records)} House PTR records")
        # TODO: normalize and insert into DB
        return records
    except Exception as e:
        logger.error(f"House scraper error: {e}")
        return []


def run_senate_scraper():
    """Scrape Senate financial disclosures."""
    from app.scrapers.senate_disclosures import SenateDisclosureScraper
    scraper = SenateDisclosureScraper()
    logger.info("Scraping Senate disclosures...")
    try:
        records = scraper.scrape_recent_filings(max_results=50)
        logger.info(f"Found {len(records)} Senate filing records")
        # TODO: normalize and insert into DB
        return records
    except Exception as e:
        logger.error(f"Senate scraper error: {e}")
        return []


def run_propublica():
    """Fetch member and vote data from ProPublica Congress API."""
    from app.scrapers.propublica import ProPublicaClient
    client = ProPublicaClient()
    logger.info("Fetching Congress member data from ProPublica...")
    try:
        members = client.get_members(chamber='senate', congress=119)
        logger.info(f"Found {len(members)} senators")
        members += client.get_members(chamber='house', congress=119)
        logger.info(f"Total: {len(members)} members (Senate + House)")
        return members
    except Exception as e:
        logger.error(f"ProPublica error: {e}")
        return []


def main():
    parser = argparse.ArgumentParser(description='CapitolLens data scraper')
    parser.add_argument('--source', choices=['house', 'senate', 'propublica', 'all'],
                        default='all', help='Data source to scrape')
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    if args.source in ('house', 'all'):
        run_house_scraper()
    if args.source in ('senate', 'all'):
        run_senate_scraper()
    if args.source in ('propublica', 'all'):
        run_propublica()

    db.close()
    logger.info("Scraping complete.")


if __name__ == '__main__':
    main()
