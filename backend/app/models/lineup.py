from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, JSON, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class Lineup(Base):
    __tablename__ = "lineups"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    round_id = Column(String(36), ForeignKey("rounds.id"), nullable=False)
    
    # Captain
    captain_player_id = Column(String(36), ForeignKey("players.id"), nullable=True)
    
    # Status
    status = Column(String(20), default="DRAFT")  # DRAFT, COMMITTED, LOCKED
    is_locked = Column(Boolean, default=False)
    
    # Stakes
    total_stake_credits = Column(Float, nullable=False, default=0.0)
    total_stake_usd = Column(Float, nullable=False, default=0.0)
    
    # Commitments
    commit_hash = Column(String(66), nullable=True)  # Merkle leaf hash
    signature = Column(String(132), nullable=True)  # EIP-712 signature
    
    # Results
    total_points = Column(Float, default=0.0)
    effective_points = Column(Float, default=0.0)
    rank = Column(Integer, nullable=True)
    share = Column(Float, default=0.0)  # Share of prize pot
    winnings_usd = Column(Float, default=0.0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    committed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User")
    round = relationship("Round", back_populates="lineups")
    captain = relationship("Player")
    slots = relationship("LineupSlot", back_populates="lineup", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Lineup(id={self.id}, user={self.user_id}, round={self.round_id}, status={self.status})>"


class LineupSlot(Base):
    __tablename__ = "lineup_slots"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    lineup_id = Column(String(36), ForeignKey("lineups.id"), nullable=False)
    player_id = Column(String(36), ForeignKey("players.id"), nullable=False)
    
    # Stake
    stake_credits = Column(Float, nullable=False)
    stake_usd = Column(Float, nullable=False)
    token_amount = Column(Float, nullable=False, default=0.0)  # Calculated from price at lock
    
    # Status
    is_captain = Column(Boolean, default=False)
    
    # Results
    points_contribution = Column(Float, default=0.0)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    lineup = relationship("Lineup", back_populates="slots")
    player = relationship("Player")
    
    def __repr__(self):
        return f"<LineupSlot(lineup={self.lineup_id}, player={self.player_id}, stake={self.stake_credits})>"


class TeamPoints(Base):
    __tablename__ = "team_points"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    lineup_id = Column(String(36), ForeignKey("lineups.id"), nullable=False, unique=True)
    
    # Points breakdown
    raw_points = Column(Float, nullable=False, default=0.0)
    effective_points = Column(Float, nullable=False, default=0.0)
    captain_bonus = Column(Float, default=0.0)
    discovery_bonus = Column(Float, default=0.0)
    
    # Rankings
    rank = Column(Integer, nullable=True)
    percentile = Column(Float, nullable=True)
    
    # Payouts
    share = Column(Float, nullable=False, default=0.0)
    winnings_usd = Column(Float, default=0.0)
    
    calculated_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    lineup = relationship("Lineup")
    
    def __repr__(self):
        return f"<TeamPoints(lineup={self.lineup_id}, points={self.effective_points}, rank={self.rank})>"