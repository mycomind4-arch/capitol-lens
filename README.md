# CapitolLens — Congressional Financial Intelligence Platform

> Which elected officials are trading what, when, and how does it relate to their government activity?

CapitolLens aggregates **public financial disclosure data** from Congress, enriches it with market data, and creates intelligence layers that surface potential conflicts of interest — all from publicly available sources.

## What It Does

- **Tracks Congressional Trades** — Ingests Periodic Transaction Reports (PTRs) from House and Senate disclosure databases
- **Enriches with Market Data** — Adds real-time and historical stock prices, company sectors, and market context via yfinance
- **AI Intelligence Layer** — Detects suspicious trade timing relative to committee activity, scores portfolio exposure by sector, and provides a natural language research interface
- **Visualization Dashboard** — Bloomberg-terminal-style interface for browsing trades, member portfolios, and investigation graphs

## Architecture

```
Data Sources (House/Senate Disclosures, ProPublica, OpenSecrets)
    │
    ▼
Scrapers & Normalization Engine
    │
    ▼
Financial Event Database (SQLite/SQLAlchemy)
    │
    ▼
AI Intelligence Layer
├── Trade anomaly detection (timing vs committee votes)
├── Committee exposure scoring
├── Conflict-of-interest analysis
└── NL research assistant
    │
    ▼
React Dashboard + REST API (FastAPI)
```

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend API | FastAPI + SQLAlchemy + Pydantic |
| Database | SQLite (swappable for PostgreSQL) |
| Data Scraping | BeautifulSoup4 + httpx |
| Market Data | yfinance |
| AI / NLP | Rule-based scoring + OpenAI API (optional) |
| Frontend | React + Vite + Recharts + Tailwind CSS |

## Getting Started

### Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

### Seed Data

```bash
cd scripts
python seed_data.py
```

## Data Sources

All data is sourced from **publicly available** government databases:

- [House Financial Disclosure](https://disclosures-clerk.house.gov/) — Periodic Transaction Reports
- [Senate Financial Disclosure](https://efdsearch.senate.gov/) — Annual reports and PTRs
- [ProPublica Congress API](https://www.propublica.org/data/datasets/congress-api) — Members, votes, bills
- [OpenSecrets](https://www.opensecrets.org/) — Lobbying and campaign finance data
- [yfinance](https://github.com/ranaroussi/yfinance) — Stock prices and company data

## Key Principle

This tool **flags patterns, it does not accuse individuals**. The anomaly detection surfaces statistically interesting timing correlations between trades and legislative activity for further investigation by journalists, researchers, and the public.

## License

MIT
