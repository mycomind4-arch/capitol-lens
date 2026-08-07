"""Pydantic v2 schemas for data validation and API serialization."""

from datetime import date, datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field


# --- Committee Schemas ---
class CommitteeBase(BaseModel):
    """Base schema for Committee data."""

    name: str
    chamber: Optional[str] = None


class CommitteeCreate(CommitteeBase):
    """Schema for creating a Committee."""

    pass


class CommitteeResponse(CommitteeBase):
    """Schema for returning Committee details."""

    id: int
    created_date: datetime
    updated_date: datetime

    model_config = ConfigDict(from_attributes=True)


class MemberCommitteeResponse(BaseModel):
    """Schema for returning member-committee association."""

    id: int
    member_id: int
    committee_id: int
    created_date: datetime
    committee: Optional[CommitteeResponse] = None

    model_config = ConfigDict(from_attributes=True)


# --- Member Schemas ---
class MemberBase(BaseModel):
    """Base schema for Member data."""

    name: str
    party: Optional[str] = None
    state: Optional[str] = None
    chamber: Optional[str] = None
    committee_assignments: Optional[str] = None
    bio_id: Optional[str] = None


class MemberCreate(MemberBase):
    """Schema for creating a Member."""

    pass


class MemberUpdate(BaseModel):
    """Schema for updating a Member."""

    name: Optional[str] = None
    party: Optional[str] = None
    state: Optional[str] = None
    chamber: Optional[str] = None
    committee_assignments: Optional[str] = None
    bio_id: Optional[str] = None


class MemberResponse(MemberBase):
    """Schema for returning Member summary."""

    id: int
    created_date: datetime
    updated_date: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Trade Schemas ---
class TradeBase(BaseModel):
    """Base schema for Trade data."""

    member_id: int
    ticker: Optional[str] = None
    company_name: Optional[str] = None
    transaction_type: Optional[str] = None
    amount_low: Optional[int] = None
    amount_high: Optional[int] = None
    transaction_date: Optional[date] = None
    disclosure_date: Optional[date] = None
    source_document: Optional[str] = None
    owner: Optional[str] = None


class TradeCreate(TradeBase):
    """Schema for creating a Trade."""

    pass


class TradeUpdate(BaseModel):
    """Schema for updating a Trade."""

    member_id: Optional[int] = None
    ticker: Optional[str] = None
    company_name: Optional[str] = None
    transaction_type: Optional[str] = None
    amount_low: Optional[int] = None
    amount_high: Optional[int] = None
    transaction_date: Optional[date] = None
    disclosure_date: Optional[date] = None
    source_document: Optional[str] = None
    owner: Optional[str] = None


class TradeResponse(TradeBase):
    """Schema for returning Trade details including nested member name."""

    id: int
    created_date: datetime
    updated_date: datetime
    member_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class MemberDetailResponse(MemberResponse):
    """Detailed Member schema including trades and committee assignments."""

    trades: List[TradeResponse] = []
    member_committees: List[MemberCommitteeResponse] = []

    model_config = ConfigDict(from_attributes=True)


# --- Company Schemas ---
class CompanyBase(BaseModel):
    """Base schema for Company data."""

    ticker: str
    company_name: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    government_contracts: Optional[bool] = False
    lobbying_spend: Optional[float] = 0.0


class CompanyCreate(CompanyBase):
    """Schema for creating a Company."""

    pass


class CompanyUpdate(BaseModel):
    """Schema for updating a Company."""

    ticker: Optional[str] = None
    company_name: Optional[str] = None
    sector: Optional[str] = None
    industry: Optional[str] = None
    government_contracts: Optional[bool] = None
    lobbying_spend: Optional[float] = None


class CompanyResponse(CompanyBase):
    """Schema for returning Company details."""

    id: int
    created_date: datetime
    updated_date: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Bill Schemas ---
class BillBase(BaseModel):
    """Base schema for Bill data."""

    bill_number: str
    title: str
    chamber: Optional[str] = None
    status: Optional[str] = None
    vote_date: Optional[date] = None


class BillCreate(BillBase):
    """Schema for creating a Bill."""

    pass


class BillResponse(BillBase):
    """Schema for returning Bill details."""

    id: int
    created_date: datetime
    updated_date: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Vote Schemas ---
class VoteBase(BaseModel):
    """Base schema for Vote data."""

    member_id: int
    bill_id: int
    vote_position: Optional[str] = None
    vote_date: Optional[date] = None


class VoteCreate(VoteBase):
    """Schema for creating a Vote record."""

    pass


class VoteResponse(VoteBase):
    """Schema for returning Vote details."""

    id: int
    created_date: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Alert Schemas ---
class AlertBase(BaseModel):
    """Base schema for Alert data."""

    member_id: int
    trade_id: Optional[int] = None
    alert_type: str
    description: Optional[str] = None
    pattern_score: Optional[int] = Field(default=0, ge=0, le=100)


class AlertCreate(AlertBase):
    """Schema for creating an Alert."""

    pass


class AlertResponse(AlertBase):
    """Schema for returning Alert details."""

    id: int
    created_date: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Legislation Schemas ---
class LegislationBase(BaseModel):
    """Base schema for Legislation data."""

    bill_id: int
    member_id: int
    description: Optional[str] = None


class LegislationCreate(LegislationBase):
    """Schema for creating a Legislation record."""

    pass


class LegislationResponse(LegislationBase):
    """Schema for returning Legislation details."""

    id: int
    created_date: datetime

    model_config = ConfigDict(from_attributes=True)
