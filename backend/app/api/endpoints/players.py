from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from sqlalchemy.orm import selectinload
from typing import List, Optional
import structlog

from app.core.database import get_db
from app.models.player import Player, Team
from app.schemas.player import PlayerResponse, PlayerListResponse, PlayerFilters
from app.services.pricing import PricingService

router = APIRouter()
logger = structlog.get_logger()


@router.get("", response_model=PlayerListResponse)
async def get_players(
    search: Optional[str] = Query(None, description="Search by player name"),
    team: Optional[str] = Query(None, description="Filter by team"),
    position: Optional[str] = Query(None, description="Filter by position"),
    sort: Optional[str] = Query("name", description="Sort field"),
    order: Optional[str] = Query("asc", description="Sort order"),
    limit: int = Query(50, le=100),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db)
):
    """Get players with filtering and sorting"""
    try:
        # Base query with eager loading of team relationship
        query = select(Player).options(
            selectinload(Player.team)
        ).join(Team)
        
        # Apply filters
        filters = []
        if search:
            filters.append(Player.name.ilike(f"%{search}%"))
        if team:
            filters.append(Team.name.ilike(f"%{team}%"))
        if position:
            filters.append(Player.position == position.upper())
        
        if filters:
            query = query.where(and_(*filters))
        
        # Apply sorting
        sort_field = getattr(Player, sort, Player.name)
        if order.lower() == "desc":
            sort_field = sort_field.desc()
        query = query.order_by(sort_field)
        
        # Apply pagination
        query = query.offset(offset).limit(limit)
        
        result = await db.execute(query)
        players = result.scalars().all()
        
        # Get total count for pagination - use func.count() for efficiency
        count_query = select(func.count(Player.id)).join(Team)
        if filters:
            count_query = count_query.where(and_(*filters))
        count_result = await db.execute(count_query)
        total = count_result.scalar()
        
        return PlayerListResponse(
            data=[PlayerResponse.model_validate(player) for player in players],
            total=total,
            limit=limit,
            offset=offset
        )
        
    except Exception as e:
        logger.error(f"Error fetching players: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch players")


@router.get("/{player_id}", response_model=PlayerResponse)
async def get_player(
    player_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get player details by ID"""
    try:
        query = select(Player).options(
            selectinload(Player.team)
        ).where(Player.id == player_id)
        result = await db.execute(query)
        player = result.scalar_one_or_none()
        
        if not player:
            raise HTTPException(status_code=404, detail="Player not found")
        
        return PlayerResponse.model_validate(player)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching player {player_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch player")


@router.get("/{player_id}/market-data")
async def get_player_market_data(
    player_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get detailed market data for a player"""
    try:
        query = select(Player).where(Player.id == player_id)
        result = await db.execute(query)
        player = result.scalar_one_or_none()
        
        if not player:
            raise HTTPException(status_code=404, detail="Player not found")
        
        # Get market data from pricing service
        pricing_service = PricingService()
        market_data = await pricing_service.get_market_data(player_id)
        
        return {
            "player_id": player_id,
            "market_price": player.current_market_price,
            "index_price": player.current_index_price,
            "basis": player.current_basis,
            "ownership": player.current_ownership,
            "volume_24h": market_data.get("volume_24h", 0),
            "price_change_24h": market_data.get("price_change_24h", 0),
            "liquidity_depth": market_data.get("liquidity_depth", 0),
            "form_multiplier": player.form_multiplier,
            "popularity_factor": player.popularity_factor,
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching market data for player {player_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch market data")