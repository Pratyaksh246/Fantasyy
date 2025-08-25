from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import List
import structlog

from app.core.database import get_db
from app.models.user import User
from app.services.auth import get_current_user

router = APIRouter()
logger = structlog.get_logger()


class LineupSlotRequest(BaseModel):
    player_id: str
    stake_credits: float
    is_captain: bool = False


class LineupRequest(BaseModel):
    round_id: str
    slots: List[LineupSlotRequest]


@router.post("/draft")
async def save_draft_lineup(
    request: LineupRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Save draft lineup"""
    try:
        # Validate lineup constraints
        if len(request.slots) < 1 or len(request.slots) > 11:
            raise HTTPException(status_code=400, detail="Lineup must have 1-11 players")
        
        captain_count = sum(1 for slot in request.slots if slot.is_captain)
        if captain_count > 1:
            raise HTTPException(status_code=400, detail="Only one captain allowed")
        
        total_stake = sum(slot.stake_credits for slot in request.slots)
        if total_stake <= 0:
            raise HTTPException(status_code=400, detail="Total stake must be positive")
        
        # Mock response for development
        return {
            "lineup_id": "mock-lineup-id",
            "round_id": request.round_id,
            "total_stake": total_stake,
            "status": "DRAFT",
            "slots": len(request.slots),
            "message": "Draft lineup saved successfully"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error saving draft lineup: {e}")
        raise HTTPException(status_code=500, detail="Failed to save lineup")


@router.post("/commit")
async def commit_lineup(
    request: LineupRequest,
    signature: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Commit lineup with signature"""
    try:
        # Validate signature and lineup
        # In real implementation, verify EIP-712 signature
        
        return {
            "lineup_id": "mock-committed-lineup-id",
            "round_id": request.round_id,
            "status": "COMMITTED",
            "commit_hash": "0x123abc...",
            "signature": signature,
            "message": "Lineup committed successfully"
        }
        
    except Exception as e:
        logger.error(f"Error committing lineup: {e}")
        raise HTTPException(status_code=500, detail="Failed to commit lineup")


@router.get("/{round_id}/mine")
async def get_my_lineup(
    round_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's lineup for a round"""
    try:
        # Mock response for development
        return {
            "lineup_id": "mock-lineup-id",
            "round_id": round_id,
            "user_id": str(current_user.id),
            "status": "DRAFT",
            "total_stake": 1000.0,
            "slots": [
                {
                    "player_id": "player-1",
                    "player_name": "Mohamed Salah",
                    "stake_credits": 200,
                    "is_captain": True
                },
                {
                    "player_id": "player-2", 
                    "player_name": "Erling Haaland",
                    "stake_credits": 300,
                    "is_captain": False
                }
            ],
            "created_at": "2024-01-15T10:00:00Z"
        }
        
    except Exception as e:
        logger.error(f"Error fetching lineup for round {round_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch lineup")