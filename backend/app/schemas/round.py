from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from uuid import UUID


class RoundBase(BaseModel):
    id: UUID
    gameweek: int
    season: str
    status: str
    lock_timestamp: datetime
    claim_end_timestamp: datetime
    entry_fee: float
    total_entries: int
    prize_pot_usd: float
    total_participants: int


class RoundResponse(RoundBase):
    protocol_fee_rate: float
    protocol_revenue: float
    merkle_root: Optional[str] = None
    finalized_at: Optional[datetime] = None
    settlement_hash: Optional[str] = None
    created_at: datetime
    
    model_config = {"from_attributes": True}


class RoundListResponse(BaseModel):
    data: List[RoundResponse]
    total: int
    limit: int
    offset: int