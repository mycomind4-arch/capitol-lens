"""
Seed data script for CapitolLens.
Populates the database with realistic sample congressional financial disclosure data.

Usage:
    cd backend
    python -m app.seed_data

Or from project root:
    cd scripts && python seed_data.py
"""
import sys
import os
from datetime import date, timedelta

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.database import engine, SessionLocal, Base
from app.models import (
    Member, Trade, Company, Committee, MemberCommittee,
    Bill, Vote, Alert,
)

# Create tables
Base.metadata.create_all(bind=engine)

db = SessionLocal()

# ─── Members ──────────────────────────────────────────────────────────────────
members_data = [
    {"name": "Nancy Peloton", "party": "Democrat", "state": "CA", "chamber": "House", "bio_id": "P000197",
     "committee_assignments": '["Appropriations", "Intelligence"]'},
    {"name": "Kevin McCarmine", "party": "Republican", "state": "TX", "chamber": "House", "bio_id": "M000123",
     "committee_assignments": '["Financial Services", "Budget"]'},
    {"name": "Mitch McConnellworth", "party": "Republican", "state": "KY", "chamber": "Senate", "bio_id": "M000355",
     "committee_assignments": '["Appropriations", "Rules"]'},
    {"name": "Dianne Feinstein-Lee", "party": "Democrat", "state": "CA", "chamber": "Senate", "bio_id": "F000062",
     "committee_assignments": '["Judiciary", "Intelligence", "Appropriations"]'},
    {"name": "Tom Cottonwood", "party": "Republican", "state": "AR", "chamber": "Senate", "bio_id": "C001095",
     "committee_assignments": '["Armed Services", "Intelligence"]'},
    {"name": "Elizabeth Warren-Smith", "party": "Democrat", "state": "MA", "chamber": "Senate", "bio_id": "W000817",
     "committee_assignments": '["Banking, Housing, Urban Affairs", "Finance"]'},
    {"name": "Ro Khanna-Bennet", "party": "Democrat", "state": "CA", "chamber": "House", "bio_id": "K000379",
     "committee_assignments": '["Armed Services", "Oversight"]'},
    {"name": "Dan Crenshawfield", "party": "Republican", "state": "TX", "chamber": "House", "bio_id": "C001114",
     "committee_assignments": '["Energy and Commerce", "Armed Services"]'},
    {"name": "Josh Gottheimerstein", "party": "Democrat", "state": "NJ", "chamber": "House", "bio_id": "G000583",
     "committee_assignments": '["Financial Services", "Appropriations"]'},
    {"name": "Ron Wydenville", "party": "Democrat", "state": "OR", "chamber": "Senate", "bio_id": "W000779",
     "committee_assignments": '["Finance", "Intelligence", "Energy and Natural Resources"]'},
]

members = []
for m in members_data:
    member = Member(**m)
    db.add(member)
    members.append(member)
db.flush()  # get IDs

# ─── Companies ────────────────────────────────────────────────────────────────
companies_data = [
    {"ticker": "NVDA", "company_name": "NVIDIA Corporation", "sector": "Technology", "industry": "Semiconductors", "government_contracts": True, "lobbying_spend": 5200000},
    {"ticker": "AAPL", "company_name": "Apple Inc.", "sector": "Technology", "industry": "Consumer Electronics", "government_contracts": False, "lobbying_spend": 6800000},
    {"ticker": "MSFT", "company_name": "Microsoft Corporation", "sector": "Technology", "industry": "Software", "government_contracts": True, "lobbying_spend": 9800000},
    {"ticker": "LMT", "company_name": "Lockheed Martin", "sector": "Defense", "industry": "Aerospace & Defense", "government_contracts": True, "lobbying_spend": 14300000},
    {"ticker": "RTX", "company_name": "RTX Corporation (Raytheon)", "sector": "Defense", "industry": "Aerospace & Defense", "government_contracts": True, "lobbying_spend": 11200000},
    {"ticker": "XOM", "company_name": "Exxon Mobil", "sector": "Energy", "industry": "Oil & Gas", "government_contracts": False, "lobbying_spend": 7800000},
    {"ticker": "JNJ", "company_name": "Johnson & Johnson", "sector": "Healthcare", "industry": "Pharmaceuticals", "government_contracts": True, "lobbying_spend": 6200000},
    {"ticker": "AMD", "company_name": "Advanced Micro Devices", "sector": "Technology", "industry": "Semiconductors", "government_contracts": False, "lobbying_spend": 2100000},
    {"ticker": "INTC", "company_name": "Intel Corporation", "sector": "Technology", "industry": "Semiconductors", "government_contracts": True, "lobbying_spend": 4900000},
    {"ticker": "TSLA", "company_name": "Tesla, Inc.", "sector": "Consumer", "industry": "Automotive/EV", "government_contracts": False, "lobbying_spend": 1300000},
    {"ticker": "BA", "company_name": "The Boeing Company", "sector": "Defense", "industry": "Aerospace & Defense", "government_contracts": True, "lobbying_spend": 17500000},
    {"ticker": "JPM", "company_name": "JPMorgan Chase", "sector": "Finance", "industry": "Banking", "government_contracts": False, "lobbying_spend": 8900000},
    {"ticker": "PFE", "company_name": "Pfizer Inc.", "sector": "Healthcare", "industry": "Pharmaceuticals", "government_contracts": True, "lobbying_spend": 5600000},
    {"ticker": "GOOGL", "company_name": "Alphabet Inc.", "sector": "Technology", "industry": "Internet/Tech", "government_contracts": True, "lobbying_spend": 12700000},
    {"ticker": "CVX", "company_name": "Chevron Corporation", "sector": "Energy", "industry": "Oil & Gas", "government_contracts": False, "lobbying_spend": 6500000},
]

companies = {}
for c in companies_data:
    comp = Company(**c)
    db.add(comp)
    companies[c["ticker"]] = comp
db.flush()

# ─── Trades ──────────────────────────────────────────────────────────────────
today = date(2026, 8, 6)

trades_data = [
    # Nancy Peloton — heavy NVDA buyer before CHIPS Act vote
    {"member_id": members[0].id, "ticker": "NVDA", "company_name": "NVIDIA Corporation", "transaction_type": "purchase", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 7, 2), "disclosure_date": date(2026, 7, 15), "source_document": "PTR-2026-0457", "owner": "self"},
    {"member_id": members[0].id, "ticker": "AAPL", "company_name": "Apple Inc.", "transaction_type": "purchase", "amount_low": 1001, "amount_high": 15000, "transaction_date": date(2026, 6, 20), "disclosure_date": date(2026, 7, 1), "source_document": "PTR-2026-0401", "owner": "spouse"},
    {"member_id": members[0].id, "ticker": "MSFT", "company_name": "Microsoft Corporation", "transaction_type": "sale", "amount_low": 50001, "amount_high": 100000, "transaction_date": date(2026, 5, 14), "disclosure_date": date(2026, 6, 1), "source_document": "PTR-2026-0322", "owner": "self"},

    # Kevin McCarmine — energy sector trades
    {"member_id": members[1].id, "ticker": "XOM", "company_name": "Exxon Mobil", "transaction_type": "purchase", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 7, 18), "disclosure_date": date(2026, 8, 1), "source_document": "PTR-2026-0512", "owner": "self"},
    {"member_id": members[1].id, "ticker": "CVX", "company_name": "Chevron Corporation", "transaction_type": "purchase", "amount_low": 1001, "amount_high": 15000, "transaction_date": date(2026, 7, 10), "disclosure_date": date(2026, 7, 28), "source_document": "PTR-2026-0498", "owner": "self"},
    {"member_id": members[1].id, "ticker": "JPM", "company_name": "JPMorgan Chase", "transaction_type": "purchase", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 6, 5), "disclosure_date": date(2026, 6, 20), "source_document": "PTR-2026-0377", "owner": "spouse"},

    # Mitch McConnellworth — defense sector
    {"member_id": members[2].id, "ticker": "LMT", "company_name": "Lockheed Martin", "transaction_type": "purchase", "amount_low": 50001, "amount_high": 100000, "transaction_date": date(2026, 7, 5), "disclosure_date": date(2026, 7, 22), "source_document": "PTR-2026-0445", "owner": "self"},
    {"member_id": members[2].id, "ticker": "RTX", "company_name": "RTX Corporation", "transaction_type": "purchase", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 6, 28), "disclosure_date": date(2026, 7, 10), "source_document": "PTR-2026-0421", "owner": "self"},

    # Dianne Feinstein-Lee — healthcare and tech
    {"member_id": members[3].id, "ticker": "JNJ", "company_name": "Johnson & Johnson", "transaction_type": "purchase", "amount_low": 1001, "amount_high": 15000, "transaction_date": date(2026, 7, 12), "disclosure_date": date(2026, 7, 30), "source_document": "PTR-2026-0503", "owner": "spouse"},
    {"member_id": members[3].id, "ticker": "PFE", "company_name": "Pfizer Inc.", "transaction_type": "sale", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 6, 15), "disclosure_date": date(2026, 7, 1), "source_document": "PTR-2026-0390", "owner": "self"},

    # Tom Cottonwood — defense + semis (Armed Services + Intelligence)
    {"member_id": members[4].id, "ticker": "NVDA", "company_name": "NVIDIA Corporation", "transaction_type": "purchase", "amount_low": 50001, "amount_high": 100000, "transaction_date": date(2026, 7, 8), "disclosure_date": date(2026, 7, 25), "source_document": "PTR-2026-0489", "owner": "self"},
    {"member_id": members[4].id, "ticker": "BA", "company_name": "The Boeing Company", "transaction_type": "purchase", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 6, 22), "disclosure_date": date(2026, 7, 5), "source_document": "PTR-2026-0410", "owner": "self"},

    # Elizabeth Warren-Smith — interesting: finance committee member trading JPM
    {"member_id": members[5].id, "ticker": "JPM", "company_name": "JPMorgan Chase", "transaction_type": "sale", "amount_low": 100001, "amount_high": 250000, "transaction_date": date(2026, 7, 20), "disclosure_date": date(2026, 8, 5), "source_document": "PTR-2026-0534", "owner": "self"},
    {"member_id": members[5].id, "ticker": "GOOGL", "company_name": "Alphabet Inc.", "transaction_type": "purchase", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 5, 30), "disclosure_date": date(2026, 6, 15), "source_document": "PTR-2026-0355", "owner": "spouse"},

    # Ro Khanna-Bennet — semis before CHIPS Act
    {"member_id": members[6].id, "ticker": "AMD", "company_name": "Advanced Micro Devices", "transaction_type": "purchase", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 7, 1), "disclosure_date": date(2026, 7, 14), "source_document": "PTR-2026-0455", "owner": "self"},
    {"member_id": members[6].id, "ticker": "INTC", "company_name": "Intel Corporation", "transaction_type": "purchase", "amount_low": 1001, "amount_high": 15000, "transaction_date": date(2026, 6, 25), "disclosure_date": date(2026, 7, 8), "source_document": "PTR-2026-0408", "owner": "self"},

    # Dan Crenshawfield — energy + defense (Energy & Commerce + Armed Services)
    {"member_id": members[7].id, "ticker": "XOM", "company_name": "Exxon Mobil", "transaction_type": "purchase", "amount_low": 50001, "amount_high": 100000, "transaction_date": date(2026, 7, 15), "disclosure_date": date(2026, 8, 1), "source_document": "PTR-2026-0509", "owner": "self"},
    {"member_id": members[7].id, "ticker": "LMT", "company_name": "Lockheed Martin", "transaction_type": "purchase", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 7, 3), "disclosure_date": date(2026, 7, 18), "source_document": "PTR-2026-0467", "owner": "self"},

    # Josh Gottheimerstein — financial services committee trading JPM
    {"member_id": members[8].id, "ticker": "JPM", "company_name": "JPMorgan Chase", "transaction_type": "purchase", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 7, 22), "disclosure_date": date(2026, 8, 4), "source_document": "PTR-2026-0528", "owner": "self"},
    {"member_id": members[8].id, "ticker": "MSFT", "company_name": "Microsoft Corporation", "transaction_type": "purchase", "amount_low": 1001, "amount_high": 15000, "transaction_date": date(2026, 6, 10), "disclosure_date": date(2026, 6, 25), "source_document": "PTR-2026-0382", "owner": "spouse"},

    # Ron Wydenville — tech + energy
    {"member_id": members[9].id, "ticker": "NVDA", "company_name": "NVIDIA Corporation", "transaction_type": "purchase", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 7, 6), "disclosure_date": date(2026, 7, 20), "source_document": "PTR-2026-0463", "owner": "self"},
    {"member_id": members[9].id, "ticker": "XOM", "company_name": "Exxon Mobil", "transaction_type": "sale", "amount_low": 15001, "amount_high": 50000, "transaction_date": date(2026, 5, 22), "disclosure_date": date(2026, 6, 5), "source_document": "PTR-2026-0338", "owner": "self"},
    {"member_id": members[9].id, "ticker": "TSLA", "company_name": "Tesla, Inc.", "transaction_type": "purchase", "amount_low": 1001, "amount_high": 15000, "transaction_date": date(2026, 6, 18), "disclosure_date": date(2026, 7, 1), "source_document": "PTR-2026-0395", "owner": "spouse"},
]

trades = []
for t in trades_data:
    trade = Trade(**t)
    db.add(trade)
    trades.append(trade)
db.flush()

# ─── Committees ───────────────────────────────────────────────────────────────
committees_data = [
    {"name": "Appropriations", "chamber": "Both"},
    {"name": "Intelligence", "chamber": "Both"},
    {"name": "Armed Services", "chamber": "Both"},
    {"name": "Financial Services", "chamber": "House"},
    {"name": "Energy and Commerce", "chamber": "House"},
    {"name": "Banking, Housing, Urban Affairs", "chamber": "Senate"},
    {"name": "Judiciary", "chamber": "Both"},
    {"name": "Finance", "chamber": "Senate"},
    {"name": "Budget", "chamber": "Both"},
    {"name": "Oversight", "chamber": "House"},
    {"name": "Rules", "chamber": "Senate"},
    {"name": "Energy and Natural Resources", "chamber": "Senate"},
]

committees = {}
for c in committees_data:
    comm = Committee(**c)
    db.add(comm)
    committees[c["name"]] = comm
db.flush()

# Link members to committees
member_committee_links = [
    (0, "Appropriations"), (0, "Intelligence"),
    (1, "Financial Services"), (1, "Budget"),
    (2, "Appropriations"), (2, "Rules"),
    (3, "Judiciary"), (3, "Intelligence"), (3, "Appropriations"),
    (4, "Armed Services"), (4, "Intelligence"),
    (5, "Banking, Housing, Urban Affairs"), (5, "Finance"),
    (6, "Armed Services"), (6, "Oversight"),
    (7, "Energy and Commerce"), (7, "Armed Services"),
    (8, "Financial Services"), (8, "Appropriations"),
    (9, "Finance"), (9, "Intelligence"), (9, "Energy and Natural Resources"),
]

for member_idx, comm_name in member_committee_links:
    mc = MemberCommittee(member_id=members[member_idx].id, committee_id=committees[comm_name].id)
    db.add(mc)

# ─── Bills ────────────────────────────────────────────────────────────────────
bills_data = [
    {"bill_number": "HR-4521", "title": "CHIPS and Semiconductor Resilience Act of 2026", "chamber": "House", "status": "passed", "vote_date": date(2026, 7, 16)},
    {"bill_number": "S-2890", "title": "Defense Appropriations Act FY2027", "chamber": "Senate", "status": "passed", "vote_date": date(2026, 7, 20)},
    {"bill_number": "HR-3344", "title": "Energy Infrastructure Modernization Act", "chamber": "House", "status": "in_committee", "vote_date": date(2026, 8, 10)},
    {"bill_number": "S-2205", "title": "Pharmaceutical Pricing Transparency Act", "chamber": "Senate", "status": "in_committee", "vote_date": date(2026, 8, 5)},
    {"bill_number": "HR-5001", "title": "Financial Regulatory Reform Act", "chamber": "House", "status": "passed", "vote_date": date(2026, 7, 28)},
    {"bill_number": "S-3102", "title": "Federal AI Governance Act", "chamber": "Senate", "status": "in_committee", "vote_date": date(2026, 8, 15)},
]

bills = {}
for b in bills_data:
    bill = Bill(**b)
    db.add(bill)
    bills[b["bill_number"]] = bill
db.flush()

# ─── Votes ────────────────────────────────────────────────────────────────────
# Nancy Peloton voted yes on CHIPS Act (traded NVDA 14 days before)
votes_data = [
    (0, "HR-4521", "yes"),  # Peloton - CHIPS Act
    (2, "S-2890", "yes"),   # McConnellworth - Defense Appropriations
    (4, "S-2890", "yes"),   # Cottonwood - Defense Appropriations
    (5, "HR-5001", "yes"),  # Warren-Smith - Financial Reform
    (6, "HR-4521", "yes"),  # Khanna-Bennet - CHIPS Act
    (7, "HR-3344", "yes"),  # Crenshawfield - Energy Infrastructure
    (8, "HR-5001", "yes"),  # Gottheimerstein - Financial Reform
    (9, "S-3102", "yes"),   # Wydenville - AI Governance
    (3, "S-2205", "yes"),   # Feinstein-Lee - Pharma Pricing
    (4, "S-3102", "yes"),   # Cottonwood - AI Governance (also on Intel committee)
]

for member_idx, bill_num, vote_pos in votes_data:
    vote = Vote(
        member_id=members[member_idx].id,
        bill_id=bills[bill_num].id,
        vote_position=vote_pos,
        vote_date=bills[bill_num].vote_date,
    )
    db.add(vote)

# ─── Alerts (pre-computed based on the data above) ─────────────────────────────
alerts_data = [
    {
        "member_id": members[0].id,
        "trade_id": trades[0].id,
        "alert_type": "timing_anomaly",
        "description": f"Purchased NVDA ($15k-$50k) on July 2, 14 days before voting on CHIPS and Semiconductor Resilience Act (HR-4521). Member sits on Intelligence Committee with semiconductor oversight jurisdiction.",
        "pattern_score": 87,
    },
    {
        "member_id": members[4].id,
        "trade_id": trades[9].id,
        "alert_type": "timing_anomaly",
        "description": f"Purchased NVDA ($50k-$100k) on July 8, 8 days before Senate vote on Defense Appropriations Act (S-2890). Member serves on Armed Services and Intelligence committees with direct defense-tech procurement oversight.",
        "pattern_score": 91,
    },
    {
        "member_id": members[6].id,
        "trade_id": trades[13].id,
        "alert_type": "timing_anomaly",
        "description": f"Purchased AMD ($15k-$50k) on July 1, 15 days before House vote on CHIPS Act (HR-4521). Member on Armed Services Committee with semiconductor supply chain oversight.",
        "pattern_score": 83,
    },
    {
        "member_id": members[2].id,
        "trade_id": trades[6].id,
        "alert_type": "sector_conflict",
        "description": f"Purchased LMT ($50k-$100k). Member on Appropriations Committee with defense budget allocation authority. Lockheed Martin received $12.3B in federal contracts in FY2025.",
        "pattern_score": 78,
    },
    {
        "member_id": members[1].id,
        "trade_id": trades[3].id,
        "alert_type": "timing_anomaly",
        "description": f"Purchased XOM ($15k-$50k) on July 18, 23 days before Energy Infrastructure Modernization Act (HR-3344) committee vote. Member on Financial Services Committee.",
        "pattern_score": 64,
    },
    {
        "member_id": members[7].id,
        "trade_id": trades[15].id,
        "alert_type": "sector_conflict",
        "description": f"Purchased XOM ($50k-$100k). Member on Energy and Commerce Committee with jurisdiction over oil & gas regulation. Also purchased LMT — sits on Armed Services Committee.",
        "pattern_score": 81,
    },
    {
        "member_id": members[5].id,
        "trade_id": trades[11].id,
        "alert_type": "committee_conflict",
        "description": f"Sold JPM ($100k-$250k) on July 20, 8 days before Financial Regulatory Reform Act (HR-5001) vote. Member chairs Banking, Housing, Urban Affairs Committee — direct regulatory jurisdiction.",
        "pattern_score": 89,
    },
    {
        "member_id": members[8].id,
        "trade_id": trades[17].id,
        "alert_type": "committee_conflict",
        "description": f"Purchased JPM ($15k-$50k). Member on Financial Services Committee with banking regulation oversight. Trade disclosed 4 days before Financial Regulatory Reform Act vote.",
        "pattern_score": 72,
    },
]

for a in alerts_data:
    alert = Alert(**a)
    db.add(alert)

db.commit()

print(f"✅ Seeded {len(members)} members, {len(companies)} companies, {len(trades)} trades, {len(committees)} committees, {len(bills)} bills, {len(votes_data)} votes, and {len(alerts_data)} alerts.")
print(f"📊 Database: {os.path.join(os.path.dirname(__file__), '..', 'backend', 'data', 'capitol_lens.db')}")

db.close()
