from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
import structlog

from app.core.database import get_db
from app.models.user import User
from app.services.auth import get_current_user

router = APIRouter()
logger = structlog.get_logger()


class SwapRequest(BaseModel):
    from_token: str
    to_token: str
    amount: float
    slippage_tolerance: float = 0.005  # 0.5%


@router.get("")
async def get_portfolio(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's portfolio"""
    try:
        # Mock portfolio data for development
        return {
            "user_id": str(current_user.id),
            "total_value_usd": 15420.50,
            "total_pnl": 2340.25,
            "tokens": [
                {
                    "player_id": "player-1",
                    "player_name": "Mohamed Salah",
                    "amount": 12.5,
                    "cost_basis": 115.2,
                    "current_value": 120.5,
                    "pnl": 66.25,
                    "pnl_percentage": 0.046
                },
                {
                    "player_id": "player-2", 
                    "player_name": "Erling Haaland",
                    "amount": 8.3,
                    "cost_basis": 142.1,
                    "current_value": 135.8,
                    "pnl": -52.29,
                    "pnl_percentage": -0.044
                }
            ],
            "last_updated": "2024-01-15T10:30:00Z"
        }
        
    except Exception as e:
        logger.error(f"Error fetching portfolio for user {current_user.id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch portfolio")


@router.post("/quote")
async def get_swap_quote(
    request: SwapRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get swap quote"""
    try:
        # Mock quote data for development
        return {
            "from_token": request.from_token,
            "to_token": request.to_token,
            "from_amount": request.amount,
            "to_amount": request.amount * 0.98,  # Mock 2% price difference
            "price_impact": 0.015,
            "gas_estimate": 0.002,  # ETH
            "minimum_received": request.amount * 0.98 * (1 - request.slippage_tolerance),
            "route": ["Uniswap V3"],
            "expires_in": 30,  # seconds
            "quote_id": "mock-quote-123"
        }
        
    except Exception as e:
        logger.error(f"Error getting swap quote: {e}")
        raise HTTPException(status_code=500, detail="Failed to get quote")


@router.post("/swap")
async def execute_swap(
    request: SwapRequest,
    quote_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Execute swap"""
    try:
        # Mock swap execution for development
        return {
            "transaction_id": "mock-tx-123",
            "status": "PENDING",
            "from_token": request.from_token,
            "to_token": request.to_token,
            "from_amount": request.amount,
            "estimated_to_amount": request.amount * 0.98,
            "tx_hash": None,  # Will be populated when confirmed
            "message": "Swap transaction submitted"
        }
        
    except Exception as e:
        logger.error(f"Error executing swap: {e}")
        raise HTTPException(status_code=500, detail="Failed to execute swap")