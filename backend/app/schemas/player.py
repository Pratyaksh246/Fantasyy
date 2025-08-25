from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID


class TeamBase(BaseModel):
    model_config = {"from_attributes": True}
    
    id: UUID
    name: str
    short_name: str
    logo_url: Optional[str] = None


class FixtureBase(BaseModel):
    id: UUID
    home_team: str
    away_team: str
    kickoff: datetime
    is_home: bool
    difficulty: int


class PlayerBase(BaseModel):
    id: UUID
    external_id: str
    name: str
    position: str
    image_url: Optional[str] = None
    injury_status: Optional[str] = None
    is_active: bool = True


class PlayerResponse(PlayerBase):
    team: TeamBase
    current_market_price: float
    current_index_price: float
    current_basis: float
    current_ownership: float
    form_multiplier: float
    popularity_factor: float
    z_score: float
    streak: int
    season_stats: Dict[str, Any]
    
    model_config = {"from_attributes": True}


class PlayerFilters(BaseModel):
    search: Optional[str] = None
    team: Optional[str] = None
    position: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    max_ownership: Optional[float] = None


class PlayerListResponse(BaseModel):
    data: List[PlayerResponse]
    total: int
    limit: int
    offset: int
    
    
class MarketDataResponse(BaseModel):
    player_id: UUID
    market_price: float
    index_price: float
    basis: float
    ownership: float
    volume_24h: float
    price_change_24h: float
    liquidity_depth: float
    form_multiplier: float
    popularity_factor: float
    last_updated: Optional[datetime] = None