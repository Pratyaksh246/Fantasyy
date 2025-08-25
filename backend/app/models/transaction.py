from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, JSON, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    
    # Transaction details
    type = Column(String(50), nullable=False, index=True)  # DEPOSIT, WITHDRAW, SWAP, BUY, SELL, REDEEM
    status = Column(String(20), default="PENDING", index=True)  # PENDING, CONFIRMED, FAILED
    
    # Blockchain
    tx_hash = Column(String(66), unique=True, nullable=True, index=True)
    block_number = Column(Integer, nullable=True)
    gas_used = Column(Integer, nullable=True)
    gas_price = Column(Float, nullable=True)
    
    # Amounts
    amount_in = Column(Float, nullable=True)
    token_in = Column(String(42), nullable=True)  # Token address
    amount_out = Column(Float, nullable=True)
    token_out = Column(String(42), nullable=True)  # Token address
    
    # Fees
    protocol_fee = Column(Float, default=0.0)
    gas_fee_usd = Column(Float, default=0.0)
    slippage = Column(Float, nullable=True)
    
    # Route info
    route = Column(JSON, nullable=True)  # AMM route details
    price_impact = Column(Float, nullable=True)
    
    # Context
    round_id = Column(String(36), ForeignKey("rounds.id"), nullable=True)
    description = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    confirmed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User")
    round = relationship("Round")
    
    def __repr__(self):
        return f"<Transaction(id={self.id}, type={self.type}, status={self.status})>"


class RedemptionToken(Base):
    __tablename__ = "redemption_tokens"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    round_id = Column(String(36), ForeignKey("rounds.id"), nullable=False)
    
    # Token details
    token_id = Column(Integer, nullable=False)  # ERC-1155 token ID or sequence
    usd_value = Column(Float, nullable=False)
    
    # Status
    is_claimed = Column(Boolean, default=False)
    claim_method = Column(String(20), nullable=True)  # TOKENS, USDC, AUTO_ALLOCATED
    
    # Expiry
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
    
    # Claims
    claimed_at = Column(DateTime(timezone=True), nullable=True)
    claim_tx_hash = Column(String(66), nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User")
    round = relationship("Round")
    claims = relationship("RedemptionClaim", back_populates="redemption_token")
    
    def __repr__(self):
        return f"<RedemptionToken(user={self.user_id}, round={self.round_id}, value=${self.usd_value})>"


class RedemptionClaim(Base):
    __tablename__ = "redemption_claims"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    redemption_token_id = Column(String(36), ForeignKey("redemption_tokens.id"), nullable=False)
    
    # Claim details
    player_id = Column(String(36), ForeignKey("players.id"), nullable=True)
    usd_amount = Column(Float, nullable=False)
    token_amount = Column(Float, nullable=True)
    
    # Execution
    execution_price = Column(Float, nullable=True)
    slippage = Column(Float, nullable=True)
    from_basket = Column(Float, default=0.0)  # Amount from losers basket
    from_market = Column(Float, default=0.0)  # Amount from DEX
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    redemption_token = relationship("RedemptionToken", back_populates="claims")
    player = relationship("Player")
    
    def __repr__(self):
        return f"<RedemptionClaim(token={self.redemption_token_id}, player={self.player_id}, amount=${self.usd_amount})>"


class LosersBasket(Base):
    __tablename__ = "losers_baskets"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    round_id = Column(String(36), ForeignKey("rounds.id"), nullable=False)
    player_id = Column(String(36), ForeignKey("players.id"), nullable=False)
    
    # Contributed amounts
    token_amount = Column(Float, nullable=False, default=0.0)
    usd_value = Column(Float, nullable=False, default=0.0)
    
    # Usage
    amount_drawn = Column(Float, default=0.0)
    amount_remaining = Column(Float, nullable=False, default=0.0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    round = relationship("Round")
    player = relationship("Player")
    
    def __repr__(self):
        return f"<LosersBasket(round={self.round_id}, player={self.player_id}, amount={self.token_amount})>"