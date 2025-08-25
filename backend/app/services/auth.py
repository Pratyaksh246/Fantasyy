from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from jose import JWTError, jwt
from datetime import datetime, timedelta
import secrets
import structlog
from eth_account.messages import encode_defunct
from eth_account import Account

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User

logger = structlog.get_logger()
security = HTTPBearer()


class AuthService:
    def __init__(self):
        self.algorithm = "HS256"
        self.access_token_expire_minutes = 60 * 24 * 7  # 7 days
        self.nonce_cache = {}  # In production, use Redis
    
    async def generate_nonce(self, address: str) -> str:
        """Generate and cache a nonce for SIWE"""
        nonce = secrets.token_hex(16)
        self.nonce_cache[address] = {
            "nonce": nonce,
            "expires_at": datetime.utcnow() + timedelta(minutes=10)
        }
        return nonce
    
    async def verify_signature(self, message: str, signature: str) -> str:
        """Verify ECDSA signature and return address"""
        try:
            # Extract nonce from message
            lines = message.split('\n')
            nonce_line = [line for line in lines if line.startswith('Nonce:')]
            if not nonce_line:
                raise ValueError("Nonce not found in message")
            
            nonce = nonce_line[0].split('Nonce: ')[1]
            
            # Encode message for signature verification
            message_hash = encode_defunct(text=message)
            
            # Recover address from signature
            recovered_address = Account.recover_message(message_hash, signature=signature)
            
            # Verify nonce exists and is valid
            address_lower = recovered_address.lower()
            if address_lower not in self.nonce_cache:
                raise ValueError("Nonce not found")
            
            cached_nonce = self.nonce_cache[address_lower]
            if cached_nonce["nonce"] != nonce:
                raise ValueError("Invalid nonce")
            
            if datetime.utcnow() > cached_nonce["expires_at"]:
                raise ValueError("Nonce expired")
            
            # Clean up used nonce
            del self.nonce_cache[address_lower]
            
            return recovered_address
            
        except Exception as e:
            logger.error(f"Signature verification failed: {e}")
            return None
    
    async def create_access_token(self, user_id: str) -> str:
        """Create JWT access token"""
        expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        to_encode = {
            "sub": user_id,
            "exp": expire,
            "iat": datetime.utcnow(),
            "type": "access"
        }
        return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=self.algorithm)
    
    async def verify_token(self, token: str) -> str:
        """Verify JWT token and return user ID"""
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[self.algorithm])
            user_id: str = payload.get("sub")
            if user_id is None:
                raise JWTError("Invalid token")
            return user_id
        except JWTError as e:
            logger.error(f"Token verification failed: {e}")
            return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db)
) -> User:
    """Get current authenticated user"""
    auth_service = AuthService()
    
    user_id = await auth_service.verify_token(credentials.credentials)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return user