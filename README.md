# CapitolLens — Congressional Financial Intelligence Platform

CapitolLens is a public-data research dashboard for exploring congressional financial disclosures. It is intended to surface records and patterns for further investigation, not to allege wrongdoing.

## Current implementation status

- FastAPI backend and React/Vite frontend are deployable.
- Dashboard and CRUD API endpoints are implemented.
- The ProPublica member importer can persist member profiles when a valid API key is configured.
- The House PTR collector downloads recent official filing PDFs and stores parsed candidates in the private `disclosure_candidates` review queue. It does **not** create `Trade` records.
- House candidates retain the filing ID, source PDF URL, filing date, disclosed amount range, and `pending_review` status. Duplicate candidates are skipped on subsequent runs.
- The House parser remains experimental. A first live-source batch imported 94 candidates from five PDFs; this is not an accuracy certification and every row requires human review.
- The Senate scraper still discovers filing metadata only; Senate transaction importing is not enabled.
- The dashboard's public-facing trade table remains unchanged and correctly shows zero trades until candidates are checked and deliberately approved through a separate workflow.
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

The House and Senate discovery commands report filing metadata. For the private House review queue, run:

```bash
python scripts/import_house_ptrs.py --lookback-days 60 --limit 100
```

This imports candidates only; it never writes to `trades`. Use `--dry-run` to test without database writes. A macOS LaunchAgent is configured on the development Mac to run this House collector daily at 6:00 a.m. local time. The Mac must be powered on and able to access the network. If it is asleep at the scheduled time, launchd runs the job after wake; if it is shut down, the next run occurs at the next scheduled time. The Senate transaction importer is not enabled.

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
