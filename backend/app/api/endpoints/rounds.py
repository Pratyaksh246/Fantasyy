from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from typing import List
import structlog

from app.core.database import get_db
from app.models.round import Round
from app.schemas.round import RoundResponse, RoundListResponse

router = APIRouter()
logger = structlog.get_logger()


@router.get("", response_model=RoundListResponse)
async def get_rounds(
    limit: int = 10,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """Get list of rounds"""
    try:
        query = select(Round).order_by(desc(Round.gameweek)).offset(offset).limit(limit)
        result = await db.execute(query)
        rounds = result.scalars().all()
        
        return RoundListResponse(
            data=[RoundResponse.model_validate(round) for round in rounds],
            total=len(rounds),
            limit=limit,
            offset=offset
        )
        
    except Exception as e:
        logger.error(f"Error fetching rounds: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch rounds")


@router.get("/current", response_model=RoundResponse)
async def get_current_round(db: AsyncSession = Depends(get_db)):
    """Get current active round"""
    try:
        query = select(Round).where(
            Round.status.in_(["CREATED", "LOCKED", "LIVE", "OPEN"])
        ).order_by(desc(Round.gameweek)).limit(1)
        
        result = await db.execute(query)
        round = result.scalar_one_or_none()
        
        if not round:
            # Create a mock round for development
            round = Round(
                gameweek=15,
                season="2024-25",
                status="CREATED",
                lock_timestamp="2024-01-20T12:00:00Z",
                claim_end_timestamp="2024-01-21T12:00:00Z",
                entry_fee=10.0,
                total_entries=8432,
                prize_pot_usd=2400000.0
            )
        
        return RoundResponse.model_validate(round)
        
    except Exception as e:
        logger.error(f"Error fetching current round: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch current round")


@router.get("/{round_id}", response_model=RoundResponse)
async def get_round(
    round_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get round by ID"""
    try:
        query = select(Round).where(Round.id == round_id)
        result = await db.execute(query)
        round = result.scalar_one_or_none()
        
        if not round:
            raise HTTPException(status_code=404, detail="Round not found")
        
        return RoundResponse.model_validate(round)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching round {round_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch round")