from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, JSON, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
import uuid

from app.core.database import Base


class Player(Base):
    __tablename__ = "players"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    external_id = Column(String(50), unique=True, index=True, nullable=False)  # From stats API
    name = Column(String(100), nullable=False, index=True)
    team_id = Column(String(36), ForeignKey("teams.id"), nullable=False)
    position = Column(String(10), nullable=False, index=True)  # GK, DEF, MID, FWD
    
    # Token info
    token_address = Column(String(42), unique=True, nullable=True)
    token_symbol = Column(String(20), nullable=True)
    token_decimals = Column(Integer, default=18)
    
    # Pricing
    base_price = Column(Float, nullable=False, default=50.0)  # Base price in USD
    current_market_price = Column(Float, nullable=False, default=50.0)
    current_index_price = Column(Float, nullable=False, default=50.0)
    current_basis = Column(Float, nullable=False, default=0.0)
    
    # Form metrics
    form_multiplier = Column(Float, nullable=False, default=1.0)
    z_score = Column(Float, nullable=False, default=0.0)
    streak = Column(Integer, nullable=False, default=0)
    rolling_average = Column(Float, nullable=False, default=0.0)
    
    # Ownership data
    current_ownership = Column(Float, nullable=False, default=0.0)
    popularity_factor = Column(Float, nullable=False, default=1.0)
    
    # Stats
    season_stats = Column(JSON, default={
        "minutes": 0,
        "goals": 0,
        "assists": 0,
        "clean_sheets": 0,
        "saves": 0,
        "yellow_cards": 0,
        "red_cards": 0,
        "own_goals": 0,
        "penalties_missed": 0,
        "penalties_saved": 0
    })
    
    # Metadata
    image_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    injury_status = Column(String(50), nullable=True)  # fit, doubt, out, injured
    news = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    team = relationship("Team", back_populates="players")
    fixtures = relationship("PlayerFixture", back_populates="player")
    
    def __repr__(self):
        return f"<Player(id={self.id}, name={self.name}, team={self.team.name if self.team else 'N/A'})>"


class Team(Base):
    __tablename__ = "teams"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    external_id = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=False)
    short_name = Column(String(10), nullable=False)
    logo_url = Column(String(500), nullable=True)
    
    # League info
    league = Column(String(50), default="Premier League")
    strength = Column(Integer, default=3)  # 1-5 scale
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    players = relationship("Player", back_populates="team")
    
    def __repr__(self):
        return f"<Team(id={self.id}, name={self.name})>"


class PlayerFixture(Base):
    __tablename__ = "player_fixtures"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    player_id = Column(String(36), ForeignKey("players.id"), nullable=False)
    fixture_id = Column(String(36), ForeignKey("fixtures.id"), nullable=False)
    
    # Fixture context
    is_home = Column(Boolean, nullable=False)
    difficulty = Column(Integer, default=3)  # 1-5 scale
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    player = relationship("Player", back_populates="fixtures")
    fixture = relationship("Fixture", back_populates="players")


class Fixture(Base):
    __tablename__ = "fixtures"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    external_id = Column(String(50), unique=True, index=True, nullable=False)
    
    home_team_id = Column(String(36), ForeignKey("teams.id"), nullable=False)
    away_team_id = Column(String(36), ForeignKey("teams.id"), nullable=False)
    
    kickoff = Column(DateTime(timezone=True), nullable=False, index=True)
    gameweek = Column(Integer, nullable=False, index=True)
    
    # Status
    status = Column(String(20), default="SCHEDULED")  # SCHEDULED, LIVE, FINISHED, CANCELLED
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    
    # Score
    home_score = Column(Integer, nullable=True)
    away_score = Column(Integer, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    home_team = relationship("Team", foreign_keys=[home_team_id])
    away_team = relationship("Team", foreign_keys=[away_team_id])
    players = relationship("PlayerFixture", back_populates="fixture")
    
    def __repr__(self):
        return f"<Fixture(id={self.id}, home={self.home_team.name if self.home_team else 'N/A'} vs {self.away_team.name if self.away_team else 'N/A'})>"