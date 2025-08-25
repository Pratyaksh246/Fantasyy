from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, JSON, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class Round(Base):
    __tablename__ = "rounds"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    gameweek = Column(Integer, nullable=False, index=True)
    season = Column(String(10), default="2024-25")
    
    # Status
    status = Column(String(20), default="CREATED", index=True)  # CREATED, LOCKED, LIVE, FINALIZING, CLAIM, CLOSED
    
    # Timing
    lock_timestamp = Column(DateTime(timezone=True), nullable=False, index=True)
    claim_end_timestamp = Column(DateTime(timezone=True), nullable=False)
    
    # Financials
    entry_fee = Column(Float, default=10.0)  # USDC
    protocol_fee_rate = Column(Float, default=0.003)  # 0.3%
    total_entries = Column(Integer, default=0)
    prize_pot_usd = Column(Float, default=0.0)
    protocol_revenue = Column(Float, default=0.0)
    
    # Commitments
    merkle_root = Column(String(66), nullable=True)  # 0x prefixed hash
    total_participants = Column(Integer, default=0)
    
    # Settlement
    finalized_at = Column(DateTime(timezone=True), nullable=True)
    settlement_hash = Column(String(66), nullable=True)  # Transaction hash
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    lineups = relationship("Lineup", back_populates="round")
    ownership_snapshots = relationship("OwnershipSnapshot", back_populates="round")
    player_scores = relationship("PlayerScore", back_populates="round")
    
    def __repr__(self):
        return f"<Round(id={self.id}, gameweek={self.gameweek}, status={self.status})>"


class OwnershipSnapshot(Base):
    __tablename__ = "ownership_snapshots"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    round_id = Column(String(36), ForeignKey("rounds.id"), nullable=False)
    player_id = Column(String(36), ForeignKey("players.id"), nullable=False)
    
    # Ownership metrics
    ownership_share = Column(Float, nullable=False)  # 0.0 to 1.0
    total_credits_staked = Column(Float, nullable=False)
    total_lineups = Column(Integer, nullable=False)
    captain_count = Column(Integer, default=0)
    
    # Calculated factors
    popularity_factor = Column(Float, nullable=False, default=1.0)
    is_over_owned = Column(Boolean, default=False)
    is_under_owned = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    round = relationship("Round", back_populates="ownership_snapshots")
    player = relationship("Player")
    
    def __repr__(self):
        return f"<OwnershipSnapshot(round={self.round_id}, player={self.player_id}, ownership={self.ownership_share:.2%})>"


class PlayerScore(Base):
    __tablename__ = "player_scores"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    round_id = Column(String(36), ForeignKey("rounds.id"), nullable=False)
    player_id = Column(String(36), ForeignKey("players.id"), nullable=False)
    
    # Raw stats
    minutes_played = Column(Integer, default=0)
    goals = Column(Integer, default=0)
    assists = Column(Integer, default=0)
    clean_sheet = Column(Boolean, default=False)
    saves = Column(Integer, default=0)
    yellow_cards = Column(Integer, default=0)
    red_cards = Column(Integer, default=0)
    own_goals = Column(Integer, default=0)
    penalties_missed = Column(Integer, default=0)
    penalties_saved = Column(Integer, default=0)
    
    # Calculated scores
    raw_points = Column(Float, nullable=False, default=0.0)
    effective_points = Column(Float, nullable=False, default=0.0)
    
    # Bonuses
    discovery_bonus = Column(Float, default=0.0)
    captain_multiplier = Column(Float, default=1.0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    round = relationship("Round", back_populates="player_scores")
    player = relationship("Player")
    
    def __repr__(self):
        return f"<PlayerScore(round={self.round_id}, player={self.player_id}, points={self.raw_points})>"