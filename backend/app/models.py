"""SQLAlchemy ORM models for CapitolLens application."""

from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Boolean,
    Float,
    Date,
    DateTime,
    ForeignKey,
    JSON,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from app.database import Base


class Member(Base):
    """Congressional member model."""

    __tablename__ = "members"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    party = Column(String, nullable=True)
    state = Column(String, nullable=True)
    chamber = Column(String, nullable=True)  # House / Senate
    committee_assignments = Column(Text, nullable=True)  # JSON string
    bio_id = Column(String, nullable=True)
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    trades = relationship("Trade", back_populates="member", cascade="all, delete-orphan")
    member_committees = relationship(
        "MemberCommittee", back_populates="member", cascade="all, delete-orphan"
    )
    votes = relationship("Vote", back_populates="member", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="member", cascade="all, delete-orphan")
    legislations = relationship(
        "Legislation", back_populates="member", cascade="all, delete-orphan"
    )


class Trade(Base):
    """Congressional financial trade transaction model."""

    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    ticker = Column(String, index=True, nullable=True)
    company_name = Column(String, nullable=True)
    transaction_type = Column(String, nullable=True)  # buy/sale/exchange
    amount_low = Column(Integer, nullable=True)
    amount_high = Column(Integer, nullable=True)
    transaction_date = Column(Date, nullable=True)
    disclosure_date = Column(Date, nullable=True)
    source_document = Column(String, nullable=True)
    owner = Column(String, nullable=True)  # self/spouse/dependent
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    member = relationship("Member", back_populates="trades")
    alerts = relationship("Alert", back_populates="trade", cascade="all, delete-orphan")

    @property
    def member_name(self) -> Optional[str]:
        """Convenience property for retrieving member name in schemas."""
        return self.member.name if self.member else None


class DisclosureCandidate(Base):
    """Private, unreviewed filing-derived candidate; never shown as a confirmed trade."""

    __tablename__ = "disclosure_candidates"
    __table_args__ = (UniqueConstraint("source_key", name="uq_disclosure_candidate_source_key"),)

    id = Column(Integer, primary_key=True, index=True)
    source_key = Column(String(64), nullable=False, index=True)
    chamber = Column(String(16), nullable=False)
    filing_id = Column(String(64), nullable=False, index=True)
    member_name = Column(String, nullable=True)
    filing_date = Column(Date, nullable=True)
    source_url = Column(Text, nullable=False)
    payload = Column(JSON, nullable=False)
    review_status = Column(String(32), nullable=False, default="pending_review", index=True)
    created_date = Column(DateTime, default=datetime.utcnow)
    reviewed_date = Column(DateTime, nullable=True)


class Company(Base):
    """Corporate entity model for tracked stocks and lobbying analytics."""

    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    ticker = Column(String, unique=True, index=True, nullable=False)
    company_name = Column(String, nullable=False)
    sector = Column(String, nullable=True)
    industry = Column(String, nullable=True)
    government_contracts = Column(Boolean, default=False)
    lobbying_spend = Column(Float, default=0.0)
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Committee(Base):
    """Congressional committee model."""

    __tablename__ = "committees"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    chamber = Column(String, nullable=True)
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    member_committees = relationship(
        "MemberCommittee", back_populates="committee", cascade="all, delete-orphan"
    )


class MemberCommittee(Base):
    """Association table connecting members and committees."""

    __tablename__ = "member_committees"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    committee_id = Column(Integer, ForeignKey("committees.id"), nullable=False)
    created_date = Column(DateTime, default=datetime.utcnow)

    # Relationships
    member = relationship("Member", back_populates="member_committees")
    committee = relationship("Committee", back_populates="member_committees")


class Bill(Base):
    """Legislative bill model."""

    __tablename__ = "bills"

    id = Column(Integer, primary_key=True, index=True)
    bill_number = Column(String, index=True, nullable=False)
    title = Column(String, nullable=False)
    chamber = Column(String, nullable=True)
    status = Column(String, nullable=True)
    vote_date = Column(Date, nullable=True)
    created_date = Column(DateTime, default=datetime.utcnow)
    updated_date = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    votes = relationship("Vote", back_populates="bill", cascade="all, delete-orphan")
    legislations = relationship(
        "Legislation", back_populates="bill", cascade="all, delete-orphan"
    )


class Vote(Base):
    """Member vote position on a legislative bill."""

    __tablename__ = "votes"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    bill_id = Column(Integer, ForeignKey("bills.id"), nullable=False)
    vote_position = Column(String, nullable=True)  # yes/no/not_voting
    vote_date = Column(Date, nullable=True)
    created_date = Column(DateTime, default=datetime.utcnow)

    # Relationships
    member = relationship("Member", back_populates="votes")
    bill = relationship("Bill", back_populates="votes")


class Alert(Base):
    """Suspicious trading pattern alert model."""

    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    trade_id = Column(Integer, ForeignKey("trades.id"), nullable=True)
    alert_type = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    pattern_score = Column(Integer, nullable=True)  # 0-100
    created_date = Column(DateTime, default=datetime.utcnow)

    # Relationships
    member = relationship("Member", back_populates="alerts")
    trade = relationship("Trade", back_populates="alerts")


class Legislation(Base):
    """Legislation sponsorship or association model."""

    __tablename__ = "legislations"

    id = Column(Integer, primary_key=True, index=True)
    bill_id = Column(Integer, ForeignKey("bills.id"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    description = Column(Text, nullable=True)
    created_date = Column(DateTime, default=datetime.utcnow)

    # Relationships
    bill = relationship("Bill", back_populates="legislations")
    member = relationship("Member", back_populates="legislations")
