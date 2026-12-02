"""Database configuration and session management for CapitolLens API.

Set DATABASE_URL to a persistent PostgreSQL URL in production. SQLite remains
available for local development, but ephemeral hosting filesystems are not
durable across restarts or redeployments.
"""

import os
from typing import Generator
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
# Load local Neon CLI variables for development; hosted environments use their
# configured environment variables and take precedence (override=False).
load_dotenv(os.path.join(PROJECT_ROOT, ".env.local"))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

database_url = os.environ.get("DATABASE_URL", "").strip()
if database_url:
    # Render and some providers expose postgres://; SQLAlchemy expects
    # postgresql:// (or the psycopg dialect explicitly).
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    if database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://", "postgresql+psycopg://", 1
        )
    SQLALCHEMY_DATABASE_URL = database_url
else:
    DB_PATH = os.path.join(DATA_DIR, "capitol_lens.db")
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH}"

engine_options = {"pool_pre_ping": True}
if SQLALCHEMY_DATABASE_URL.startswith("sqlite:"):
    engine_options["connect_args"] = {"check_same_thread": False}

engine = create_engine(SQLALCHEMY_DATABASE_URL, **engine_options)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """Provide a transactional database session context for FastAPI handlers."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
