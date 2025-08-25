from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
import structlog

from app.core.database import get_db

router = APIRouter()
logger = structlog.get_logger()


@router.get("/{round_id}")
async def get_live_events(
    round_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get live events for a round"""
    try:
        # Mock live events for development
        return {
            "round_id": round_id,
            "status": "LIVE",
            "events": [
                {
                    "id": "event-1",
                    "type": "GOAL",
                    "player_id": "player-1",
                    "player_name": "Mohamed Salah",
                    "timestamp": "2024-01-15T15:23:00Z",
                    "minute": 23,
                    "description": "Goal scored",
                    "points_awarded": 4
                },
                {
                    "id": "event-2",
                    "type": "ASSIST",
                    "player_id": "player-3",
                    "player_name": "Kevin De Bruyne", 
                    "timestamp": "2024-01-15T15:23:00Z",
                    "minute": 23,
                    "description": "Assist",
                    "points_awarded": 3
                }
            ],
            "last_updated": "2024-01-15T15:25:00Z"
        }
        
    except Exception as e:
        logger.error(f"Error fetching live events for round {round_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch live events")


@router.get("/{round_id}/leaderboard")
async def get_live_leaderboard(
    round_id: str,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """Get live leaderboard for a round"""
    try:
        # Mock leaderboard for development
        return {
            "round_id": round_id,
            "total_participants": 8432,
            "leaderboard": [
                {
                    "rank": 1,
                    "user_id": "user-1",
                    "username": "crypto_trader_123",
                    "points": 87.5,
                    "team_value": 1200.0,
                    "captain": "Mohamed Salah"
                },
                {
                    "rank": 2, 
                    "user_id": "user-2",
                    "username": "fantasy_pro",
                    "points": 84.2,
                    "team_value": 1150.0,
                    "captain": "Erling Haaland"
                }
            ],
            "last_updated": "2024-01-15T15:25:00Z"
        }
        
    except Exception as e:
        logger.error(f"Error fetching leaderboard for round {round_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch leaderboard")