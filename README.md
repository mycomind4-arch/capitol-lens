# CapitolLens — Congressional Financial Intelligence Platform

CapitolLens is a public-data research dashboard for exploring congressional financial disclosures. It is intended to surface records and patterns for further investigation, not to allege wrongdoing.

## Current implementation status

- FastAPI backend and React/Vite frontend are deployable.
- Dashboard and CRUD API endpoints are implemented.
- The ProPublica member importer can persist member profiles when a valid API key is configured.
- House and Senate scrapers currently discover filing metadata. They do **not** yet parse filing documents into normalized Trade records or persist those trades.
- The dashboard will correctly show zero trades until a verified trade-import pipeline is completed and run.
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

These commands currently report discovered filing metadata only. They do not populate the trades table. A follow-on implementation must parse official filing documents, normalize each transaction, retain source URLs and filing dates, deduplicate records, and only then insert Trade rows.

## Data sources

- [U.S. House Financial Disclosure](https://disclosures-clerk.house.gov/)
- [U.S. Senate Electronic Financial Disclosures](https://efdsearch.senate.gov/)
- [ProPublica Congress API](https://www.propublica.org/data/datasets/congress-api)
- [OpenSecrets API](https://www.opensecrets.org/api/)
- [yfinance](https://github.com/ranaroussi/yfinance) for market context

## Data integrity

Only verified source records should be presented as actual congressional transactions. Preserve the originating filing URL and disclosure date. Amounts are disclosed in ranges; do not imply exact values. Clearly distinguish missing data from zero activity, and do not treat a timing correlation as evidence of misconduct.

## License

MIT
