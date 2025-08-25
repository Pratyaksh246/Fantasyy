from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
import structlog

from app.core.database import get_db
from app.models.user import User
from app.services.auth import AuthService, get_current_user

router = APIRouter()
logger = structlog.get_logger()
security = HTTPBearer()


class NonceRequest(BaseModel):
    address: str


class VerifyRequest(BaseModel):
    message: str
    signature: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict


@router.post("/nonce")
async def get_nonce(request: NonceRequest):
    """Generate SIWE nonce for wallet authentication"""
    try:
        auth_service = AuthService()
        nonce = await auth_service.generate_nonce(request.address)
        
        return {
            "nonce": nonce,
            "message": f"Sign this message to authenticate with Fantasy Football.\n\nNonce: {nonce}",
            "address": request.address
        }
    except Exception as e:
        logger.error(f"Error generating nonce: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate nonce")


@router.post("/verify", response_model=AuthResponse)
async def verify_signature(
    request: VerifyRequest,
    db: AsyncSession = Depends(get_db)
):
    """Verify signature and return JWT token"""
    try:
        auth_service = AuthService()
        
        # Verify the signature
        address = await auth_service.verify_signature(request.message, request.signature)
        
        if not address:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid signature"
            )
        
        # Get or create user
        query = select(User).where(User.address == address)
        result = await db.execute(query)
        user = result.scalar_one_or_none()
        
        if not user:
            user = User(address=address)
            db.add(user)
            await db.commit()
            await db.refresh(user)
        
        # Generate JWT token
        token = await auth_service.create_access_token(str(user.id))
        
        return AuthResponse(
            access_token=token,
            user={
                "id": str(user.id),
                "address": user.address,
                "username": user.username,
                "avatar_url": user.avatar_url,
                "total_winnings": user.total_winnings,
                "games_played": user.games_played,
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verifying signature: {e}")
        raise HTTPException(status_code=500, detail="Authentication failed")


@router.get("/me")
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
):
    """Get current user information"""
    return {
        "id": str(current_user.id),
        "address": current_user.address,
        "username": current_user.username,
        "avatar_url": current_user.avatar_url,
        "total_winnings": current_user.total_winnings,
        "games_played": current_user.games_played,
        "top_finish": current_user.top_finish,
        "notification_settings": current_user.notification_settings,
        "is_verified": current_user.is_verified,
        "kyc_status": current_user.kyc_status,
    }