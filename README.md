# CapitolLens — Congressional Financial Intelligence Platform

CapitolLens is a public-data research dashboard for exploring congressional financial disclosures. It is intended to surface records and patterns for further investigation, not to allege wrongdoing.

## Current implementation status

- FastAPI backend and React/Vite frontend are deployable.
- Dashboard and CRUD API endpoints are implemented.
- The ProPublica member importer can persist member profiles when a valid API key is configured.
- House and Senate discovery scrapers currently report filing metadata; they do **not** populate the trades table.
- An experimental House PTR PDF parser now extracts candidate rows for review only. It is not connected to the production importer and does not write to the database.
- The experimental parser has been smoke-tested against five official House PTR PDFs (26 candidate rows total), including stock, ETF, and Treasury-note entries. This is a parser test, not a complete accuracy certification.
- The dashboard will correctly show zero trades until a verified, legally reviewed trade-import pipeline is completed and run.
- `scripts/seed_data.py` contains demo/test data only. Do not use it as evidence or as production congressional disclosure data.

## Production database

The backend supports SQLite for local development and PostgreSQL through `DATABASE_URL`.

For hosted production, configure `DATABASE_URL` to point to a persistent PostgreSQL database. Do not rely on a local SQLite file on an ephemeral hosting filesystem: it can be lost on restart or redeployment.

Install dependencies:

```bash
cd backend
pip install -r requirements.txt
```

Run the API:

```bash
uvicorn app.main:app --reload --port 8000
```

## Frontend

```bash
cd frontend
npm install
npm run dev
```

Set `VITE_API_BASE_URL` to the API base URL, including `/api`, before building the frontend. Example:

```text
VITE_API_BASE_URL=https://your-api-host.example/api
```

## Importing congressional member profiles

Set a valid ProPublica Congress API key and configure `DATABASE_URL` to the same persistent database used by the API:

```bash
PROPUBLICA_API_KEY=your_key_here
CONGRESS_NUMBER=119
python scripts/run_scraper.py --source propublica
```

The importer upserts member profiles by bioguide ID. It does not fabricate records.

House and Senate scraper checks:

```bash
python scripts/run_scraper.py --source house
python scripts/run_scraper.py --source senate
```

These commands currently report discovered filing metadata only. They do not populate the trades table. The experimental parser can extract candidate rows from a local House PTR PDF for manual review, but it is not a production importer. A production pipeline would still need broader format coverage, source URL and filing-date provenance, reliable deduplication, validation, and legal review before any Trade rows are inserted.

## Data sources

- [U.S. House Financial Disclosure](https://disclosures-clerk.house.gov/)
- [U.S. Senate Electronic Financial Disclosures](https://efdsearch.senate.gov/)
- [ProPublica Congress API](https://www.propublica.org/data/datasets/congress-api)
- [OpenSecrets API](https://www.opensecrets.org/api/)
- [yfinance](https://github.com/ranaroussi/yfinance) for market context

## Data integrity

Only verified source records should be presented as actual congressional transactions. Preserve the originating filing URL and disclosure date. Amounts are disclosed in ranges; do not imply exact values. Clearly distinguish missing data from zero activity, and do not treat a timing correlation as evidence of misconduct.

Before collecting, republishing, or otherwise using House or Senate disclosure reports, review the applicable official portal terms and obtain legal guidance on whether the planned free public-facing news/research publication is permitted. The parser is not enabled for automated publication while that question remains unresolved.

## License

MIT
