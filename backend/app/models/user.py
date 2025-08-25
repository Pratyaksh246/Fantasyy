from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Text, JSON
from sqlalchemy.sql import func
import uuid

from app.core.database import Base


class User(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    address = Column(String(42), unique=True, index=True, nullable=False)
    username = Column(String(50), unique=True, nullable=True)
    email = Column(String(255), unique=True, nullable=True)
    avatar_url = Column(String(500), nullable=True)
    
    # Stats
    total_winnings = Column(Float, default=0.0)
    games_played = Column(Integer, default=0)
    top_finish = Column(Integer, nullable=True)
    
    # Settings
    notification_settings = Column(JSON, default={
        "goal_alerts": True,
        "lineup_reminders": True,
        "redemption_reminders": True,
        "price_alerts": False,
        "email": True,
        "push": True
    })
    
    # Metadata
    region = Column(String(10), nullable=True)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    kyc_status = Column(String(20), default="pending")  # pending, approved, rejected
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_active_at = Column(DateTime(timezone=True), nullable=True)
    
    def __repr__(self):
        return f"<User(id={self.id}, address={self.address})>"