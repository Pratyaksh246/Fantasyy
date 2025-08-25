from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass

@dataclass
class PlayerPerformance:
    player_external_id: str
    match_id: str
    minutes_played: int
    goals: int = 0
    assists: int = 0
    clean_sheets: int = 0
    saves: int = 0
    yellow_cards: int = 0
    red_cards: int = 0
    own_goals: int = 0
    penalties_missed: int = 0
    penalties_saved: int = 0
    match_date: datetime = None
    
@dataclass
class MatchData:
    external_id: str
    home_team_id: str
    away_team_id: str
    kickoff_time: datetime
    status: str  # 'scheduled', 'live', 'finished', 'postponed'
    home_score: Optional[int] = None
    away_score: Optional[int] = None
    minute: Optional[int] = None
    
@dataclass
class PlayerInfo:
    external_id: str
    name: str
    team_external_id: str
    position: str
    age: Optional[int] = None
    nationality: Optional[str] = None
    photo_url: Optional[str] = None
    injury_status: Optional[str] = None
    
@dataclass
class TeamInfo:
    external_id: str
    name: str
    short_name: str
    logo_url: Optional[str] = None
    
class FootballDataProvider(ABC):
    """Abstract base class for football data providers"""
    
    @abstractmethod
    async def get_leagues(self) -> List[Dict[str, Any]]:
        """Get available leagues"""
        pass
    
    @abstractmethod
    async def get_teams(self, league_id: str, season: int) -> List[TeamInfo]:
        """Get teams for a specific league and season"""
        pass
    
    @abstractmethod
    async def get_players(self, team_id: str, season: int) -> List[PlayerInfo]:
        """Get players for a specific team and season"""
        pass
    
    @abstractmethod
    async def get_matches(self, league_id: str, season: int, gameweek: Optional[int] = None) -> List[MatchData]:
        """Get matches for a specific league, season, and optionally gameweek"""
        pass
    
    @abstractmethod
    async def get_live_matches(self, league_id: str) -> List[MatchData]:
        """Get currently live matches"""
        pass
    
    @abstractmethod
    async def get_match_events(self, match_id: str) -> List[Dict[str, Any]]:
        """Get events (goals, cards, etc.) for a specific match"""
        pass
    
    @abstractmethod
    async def get_player_stats(self, player_id: str, season: int) -> Dict[str, Any]:
        """Get season statistics for a specific player"""
        pass
    
    @abstractmethod
    async def get_match_lineups(self, match_id: str) -> Dict[str, List[Dict[str, Any]]]:
        """Get match lineups (starting XI and substitutes)"""
        pass
    
    @abstractmethod
    async def get_player_performance(self, match_id: str) -> List[PlayerPerformance]:
        """Get detailed player performance data for a match"""
        pass
    
    @abstractmethod
    async def health_check(self) -> Dict[str, Any]:
        """Check provider health and API limits"""
        pass