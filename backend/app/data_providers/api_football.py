import httpx
import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime
from app.core.config import settings
from app.data_providers.base import (
    FootballDataProvider, 
    PlayerPerformance, 
    MatchData, 
    PlayerInfo, 
    TeamInfo
)
import structlog

logger = structlog.get_logger()

class APIFootballProvider(FootballDataProvider):
    """API-FOOTBALL.com data provider implementation"""
    
    def __init__(self):
        self.base_url = "https://v3.football.api-sports.io"
        self.headers = {
            "X-RapidAPI-Key": settings.API_FOOTBALL_KEY,
            "X-RapidAPI-Host": "v3.football.api-sports.io"
        }
        self.rate_limit_delay = 0.1  # 100ms between requests (600 req/min limit)
        
    async def _make_request(self, endpoint: str, params: Dict[str, Any] = None) -> Dict[str, Any]:
        """Make authenticated request to API-FOOTBALL"""
        url = f"{self.base_url}/{endpoint}"
        
        async with httpx.AsyncClient() as client:
            try:
                # Rate limiting
                await asyncio.sleep(self.rate_limit_delay)
                
                response = await client.get(url, headers=self.headers, params=params or {})
                response.raise_for_status()
                
                data = response.json()
                
                # Log API usage
                if 'paging' in data:
                    logger.info("API request", 
                              endpoint=endpoint, 
                              requests_today=data.get('paging', {}).get('current', 0),
                              requests_limit=data.get('paging', {}).get('total', 1000))
                
                return data
                
            except httpx.HTTPError as e:
                logger.error("API request failed", error=str(e), endpoint=endpoint)
                raise
            except Exception as e:
                logger.error("Unexpected error", error=str(e), endpoint=endpoint)
                raise
    
    async def get_leagues(self) -> List[Dict[str, Any]]:
        """Get available leagues"""
        data = await self._make_request("leagues", {"current": "true"})
        return data.get("response", [])
    
    async def get_teams(self, league_id: str, season: int) -> List[TeamInfo]:
        """Get teams for a specific league and season"""
        data = await self._make_request("teams", {
            "league": league_id,
            "season": season
        })
        
        teams = []
        for item in data.get("response", []):
            team_data = item.get("team", {})
            teams.append(TeamInfo(
                external_id=str(team_data.get("id")),
                name=team_data.get("name", ""),
                short_name=team_data.get("code", ""),
                logo_url=team_data.get("logo")
            ))
        
        return teams
    
    async def get_players(self, team_id: str, season: int) -> List[PlayerInfo]:
        """Get players for a specific team and season"""
        data = await self._make_request("players", {
            "team": team_id,
            "season": season
        })
        
        players = []
        for item in data.get("response", []):
            player_data = item.get("player", {})
            
            # Map position
            position_map = {
                "Goalkeeper": "GK",
                "Defender": "DEF", 
                "Midfielder": "MID",
                "Attacker": "FWD"
            }
            
            position = "MID"  # default
            for stat in item.get("statistics", []):
                if stat.get("games", {}).get("position"):
                    raw_position = stat.get("games", {}).get("position")
                    position = position_map.get(raw_position, "MID")
                    break
            
            players.append(PlayerInfo(
                external_id=str(player_data.get("id")),
                name=player_data.get("name", ""),
                team_external_id=team_id,
                position=position,
                age=player_data.get("age"),
                nationality=player_data.get("nationality"),
                photo_url=player_data.get("photo"),
                injury_status=player_data.get("injured")
            ))
        
        return players
    
    async def get_matches(self, league_id: str, season: int, gameweek: Optional[int] = None) -> List[MatchData]:
        """Get matches for a specific league, season, and optionally gameweek"""
        params = {
            "league": league_id,
            "season": season
        }
        
        if gameweek:
            params["round"] = f"Regular Season - {gameweek}"
        
        data = await self._make_request("fixtures", params)
        
        matches = []
        for item in data.get("response", []):
            fixture = item.get("fixture", {})
            teams = item.get("teams", {})
            goals = item.get("goals", {})
            
            # Parse status
            status_map = {
                "NS": "scheduled",
                "1H": "live",
                "HT": "live", 
                "2H": "live",
                "ET": "live",
                "P": "live",
                "FT": "finished",
                "AET": "finished",
                "PEN": "finished",
                "PST": "postponed",
                "CANC": "postponed"
            }
            
            matches.append(MatchData(
                external_id=str(fixture.get("id")),
                home_team_id=str(teams.get("home", {}).get("id", "")),
                away_team_id=str(teams.get("away", {}).get("id", "")),
                kickoff_time=datetime.fromisoformat(fixture.get("date").replace("Z", "+00:00")) if fixture.get("date") else datetime.now(),
                status=status_map.get(fixture.get("status", {}).get("short"), "scheduled"),
                home_score=goals.get("home"),
                away_score=goals.get("away"),
                minute=fixture.get("status", {}).get("elapsed")
            ))
        
        return matches
    
    async def get_live_matches(self, league_id: str) -> List[MatchData]:
        """Get currently live matches"""
        data = await self._make_request("fixtures", {
            "league": league_id,
            "live": "all"
        })
        
        matches = []
        for item in data.get("response", []):
            fixture = item.get("fixture", {})
            teams = item.get("teams", {})
            goals = item.get("goals", {})
            
            matches.append(MatchData(
                external_id=str(fixture.get("id")),
                home_team_id=str(teams.get("home", {}).get("id", "")),
                away_team_id=str(teams.get("away", {}).get("id", "")),
                kickoff_time=datetime.fromisoformat(fixture.get("date").replace("Z", "+00:00")) if fixture.get("date") else datetime.now(),
                status="live",
                home_score=goals.get("home"),
                away_score=goals.get("away"),
                minute=fixture.get("status", {}).get("elapsed")
            ))
        
        return matches
    
    async def get_match_events(self, match_id: str) -> List[Dict[str, Any]]:
        """Get events (goals, cards, etc.) for a specific match"""
        data = await self._make_request("fixtures/events", {"fixture": match_id})
        return data.get("response", [])
    
    async def get_player_stats(self, player_id: str, season: int) -> Dict[str, Any]:
        """Get season statistics for a specific player"""
        data = await self._make_request("players", {
            "id": player_id,
            "season": season
        })
        
        if data.get("response"):
            return data["response"][0]
        return {}
    
    async def get_match_lineups(self, match_id: str) -> Dict[str, List[Dict[str, Any]]]:
        """Get match lineups (starting XI and substitutes)"""
        data = await self._make_request("fixtures/lineups", {"fixture": match_id})
        
        lineups = {"home": [], "away": []}
        for team_data in data.get("response", []):
            team_id = str(team_data.get("team", {}).get("id", ""))
            players = []
            
            # Starting XI
            for player in team_data.get("startXI", []):
                player_info = player.get("player", {})
                players.append({
                    "id": str(player_info.get("id", "")),
                    "name": player_info.get("name", ""),
                    "number": player_info.get("number"),
                    "position": player_info.get("pos", ""),
                    "starting": True
                })
            
            # Substitutes
            for player in team_data.get("substitutes", []):
                player_info = player.get("player", {})
                players.append({
                    "id": str(player_info.get("id", "")),
                    "name": player_info.get("name", ""),
                    "number": player_info.get("number"),
                    "position": player_info.get("pos", ""),
                    "starting": False
                })
            
            # Determine home/away
            if not lineups["home"]:
                lineups["home"] = players
            else:
                lineups["away"] = players
        
        return lineups
    
    async def get_player_performance(self, match_id: str) -> List[PlayerPerformance]:
        """Get detailed player performance data for a match"""
        data = await self._make_request("fixtures/players", {"fixture": match_id})
        
        performances = []
        for team_data in data.get("response", []):
            for player_data in team_data.get("players", []):
                player_info = player_data.get("player", {})
                stats = player_data.get("statistics", [{}])[0]  # Take first stats object
                
                performance = PlayerPerformance(
                    player_external_id=str(player_info.get("id", "")),
                    match_id=match_id,
                    minutes_played=stats.get("games", {}).get("minutes", 0) or 0,
                    goals=stats.get("goals", {}).get("total", 0) or 0,
                    assists=stats.get("goals", {}).get("assists", 0) or 0,
                    yellow_cards=stats.get("cards", {}).get("yellow", 0) or 0,
                    red_cards=stats.get("cards", {}).get("red", 0) or 0,
                    own_goals=stats.get("goals", {}).get("own", 0) or 0,
                    penalties_missed=stats.get("penalty", {}).get("missed", 0) or 0,
                    penalties_saved=stats.get("penalty", {}).get("saved", 0) or 0
                )
                
                # Goalkeeper-specific stats
                if stats.get("goals", {}).get("saves"):
                    performance.saves = stats["goals"]["saves"]
                
                # Clean sheets (for defenders and goalkeepers)
                if stats.get("goals", {}).get("conceded") == 0 and performance.minutes_played >= 60:
                    if player_info.get("pos") in ["Goalkeeper", "Defender"]:
                        performance.clean_sheets = 1
                
                performances.append(performance)
        
        return performances
    
    async def health_check(self) -> Dict[str, Any]:
        """Check provider health and API limits"""
        try:
            data = await self._make_request("status")
            
            return {
                "status": "healthy",
                "provider": "API-FOOTBALL",
                "requests_today": data.get("requests", 0),
                "requests_limit": 1000,  # Free tier limit
                "subscription": data.get("subscription", "free")
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "provider": "API-FOOTBALL", 
                "error": str(e)
            }