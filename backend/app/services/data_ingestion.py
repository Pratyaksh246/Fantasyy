import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.data_providers.api_football import APIFootballProvider
from app.models import Player, Team, Round
from app.services.scoring import ScoringEngine
import structlog

logger = structlog.get_logger()

class DataIngestionService:
    """Coordinates data collection from external providers and updates database"""
    
    def __init__(self):
        self.provider = APIFootballProvider()
        self.scoring_engine = ScoringEngine()
        
        # Premier League configuration
        self.league_id = "39"  # Premier League
        self.current_season = 2024  # 2024-25 season
        
    async def sync_teams(self, db: Session) -> None:
        """Sync teams for current season"""
        try:
            logger.info("Starting team synchronization")
            
            teams_data = await self.provider.get_teams(self.league_id, self.current_season)
            
            for team_data in teams_data:
                # Check if team exists
                existing_team = db.query(Team).filter(
                    Team.external_id == team_data.external_id
                ).first()
                
                if existing_team:
                    # Update existing team
                    existing_team.name = team_data.name
                    existing_team.short_name = team_data.short_name
                    existing_team.logo_url = team_data.logo_url
                    existing_team.updated_at = datetime.utcnow()
                else:
                    # Create new team
                    new_team = Team(
                        external_id=team_data.external_id,
                        name=team_data.name,
                        short_name=team_data.short_name,
                        league="Premier League",
                        logo_url=team_data.logo_url
                    )
                    db.add(new_team)
            
            db.commit()
            logger.info("Team synchronization completed", teams_count=len(teams_data))
            
        except Exception as e:
            logger.error("Team synchronization failed", error=str(e))
            db.rollback()
            raise
    
    async def sync_players(self, db: Session) -> None:
        """Sync players for all teams in current season"""
        try:
            logger.info("Starting player synchronization")
            
            # Get all teams
            teams = db.query(Team).all()
            player_count = 0
            
            for team in teams:
                players_data = await self.provider.get_players(team.external_id, self.current_season)
                
                for player_data in players_data:
                    # Check if player exists
                    existing_player = db.query(Player).filter(
                        Player.external_id == player_data.external_id
                    ).first()
                    
                    if existing_player:
                        # Update existing player
                        existing_player.name = player_data.name
                        existing_player.position = player_data.position
                        existing_player.image_url = player_data.photo_url
                        existing_player.injury_status = player_data.injury_status
                        existing_player.updated_at = datetime.utcnow()
                    else:
                        # Create new player with default values
                        new_player = Player(
                            external_id=player_data.external_id,
                            name=player_data.name,
                            team_id=team.id,
                            position=player_data.position,
                            base_price=50.0,  # Default base price
                            current_market_price=50.0,
                            current_index_price=50.0,
                            current_basis=0.0,
                            form_multiplier=1.0,
                            z_score=0.0,
                            streak=0,
                            rolling_average=0.0,
                            current_ownership=0.0,
                            popularity_factor=1.0,
                            image_url=player_data.photo_url,
                            injury_status=player_data.injury_status,
                            season_stats={"games": 0, "goals": 0, "assists": 0}
                        )
                        db.add(new_player)
                        player_count += 1
                
                # Rate limiting between teams
                await asyncio.sleep(0.2)
            
            db.commit()
            logger.info("Player synchronization completed", new_players=player_count)
            
        except Exception as e:
            logger.error("Player synchronization failed", error=str(e))
            db.rollback()
            raise
    
    async def update_live_scores(self, db: Session) -> None:
        """Update live match scores and player performances"""
        try:
            logger.info("Starting live score update")
            
            # Get current live matches
            live_matches = await self.provider.get_live_matches(self.league_id)
            
            if not live_matches:
                logger.info("No live matches found")
                return
            
            for match in live_matches:
                logger.info("Processing live match", 
                           match_id=match.external_id,
                           minute=match.minute)
                
                # Get player performances for this match
                performances = await self.provider.get_player_performance(match.external_id)
                
                # Update player stats
                for perf in performances:
                    player = db.query(Player).filter(
                        Player.external_id == perf.player_external_id
                    ).first()
                    
                    if player:
                        # Calculate points using scoring engine
                        points = self.scoring_engine.calculate_match_points(
                            perf.goals,
                            perf.assists,
                            perf.clean_sheets,
                            perf.saves,
                            perf.yellow_cards,
                            perf.red_cards,
                            perf.own_goals,
                            perf.penalties_missed,
                            perf.penalties_saved,
                            perf.minutes_played,
                            player.position
                        )
                        
                        # Update season stats
                        stats = player.season_stats or {}
                        stats.update({
                            "live_points": points,
                            "live_minutes": perf.minutes_played,
                            "live_goals": perf.goals,
                            "live_assists": perf.assists
                        })
                        player.season_stats = stats
                        player.updated_at = datetime.utcnow()
                
                # Small delay between matches
                await asyncio.sleep(0.1)
            
            db.commit()
            logger.info("Live score update completed", matches_processed=len(live_matches))
            
        except Exception as e:
            logger.error("Live score update failed", error=str(e))
            db.rollback()
            raise
    
    async def process_finished_matches(self, db: Session, gameweek: int) -> None:
        """Process finished matches and update final player stats"""
        try:
            logger.info("Processing finished matches", gameweek=gameweek)
            
            # Get finished matches for the gameweek
            matches = await self.provider.get_matches(
                self.league_id, 
                self.current_season, 
                gameweek
            )
            
            finished_matches = [m for m in matches if m.status == "finished"]
            
            if not finished_matches:
                logger.info("No finished matches found", gameweek=gameweek)
                return
            
            total_performances = []
            
            for match in finished_matches:
                # Get final player performances
                performances = await self.provider.get_player_performance(match.external_id)
                total_performances.extend(performances)
                
                # Small delay between matches  
                await asyncio.sleep(0.1)
            
            # Update player season stats
            for perf in total_performances:
                player = db.query(Player).filter(
                    Player.external_id == perf.player_external_id
                ).first()
                
                if player:
                    # Calculate final points
                    points = self.scoring_engine.calculate_match_points(
                        perf.goals,
                        perf.assists,
                        perf.clean_sheets,
                        perf.saves,
                        perf.yellow_cards,
                        perf.red_cards,
                        perf.own_goals,
                        perf.penalties_missed,
                        perf.penalties_saved,
                        perf.minutes_played,
                        player.position
                    )
                    
                    # Update cumulative season stats
                    stats = player.season_stats or {}
                    stats.update({
                        "games": stats.get("games", 0) + (1 if perf.minutes_played > 0 else 0),
                        "minutes": stats.get("minutes", 0) + perf.minutes_played,
                        "goals": stats.get("goals", 0) + perf.goals,
                        "assists": stats.get("assists", 0) + perf.assists,
                        "clean_sheets": stats.get("clean_sheets", 0) + perf.clean_sheets,
                        "yellow_cards": stats.get("yellow_cards", 0) + perf.yellow_cards,
                        "red_cards": stats.get("red_cards", 0) + perf.red_cards,
                        "total_points": stats.get("total_points", 0) + points,
                        f"gw_{gameweek}_points": points
                    })
                    
                    player.season_stats = stats
                    
                    # Update form and other metrics
                    self._update_player_form(player, points, db)
            
            db.commit()
            logger.info("Finished matches processed", 
                       matches=len(finished_matches),
                       performances=len(total_performances))
            
        except Exception as e:
            logger.error("Processing finished matches failed", error=str(e))
            db.rollback()
            raise
    
    def _update_player_form(self, player: Player, latest_points: int, db: Session) -> None:
        """Update player form based on recent performances"""
        stats = player.season_stats or {}
        
        # Get last 5 gameweek points
        recent_points = []
        for i in range(1, 6):  # Last 5 gameweeks
            gw_points = stats.get(f"gw_{i}_points", 0)
            if gw_points is not None:
                recent_points.append(gw_points)
        
        if recent_points:
            avg_points = sum(recent_points) / len(recent_points)
            # Form multiplier based on recent performance vs season average
            season_avg = stats.get("total_points", 0) / max(stats.get("games", 1), 1)
            
            if season_avg > 0:
                player.form_multiplier = min(2.0, max(0.5, avg_points / season_avg))
            
            # Update streak
            if latest_points > season_avg:
                player.streak = max(0, player.streak) + 1
            else:
                player.streak = min(0, player.streak) - 1
        
        player.updated_at = datetime.utcnow()
    
    async def health_check(self) -> Dict[str, Any]:
        """Check data provider health"""
        return await self.provider.health_check()
    
    async def run_full_sync(self, db: Session) -> None:
        """Run complete data synchronization"""
        logger.info("Starting full data synchronization")
        
        try:
            await self.sync_teams(db)
            await self.sync_players(db)
            logger.info("Full data synchronization completed successfully")
            
        except Exception as e:
            logger.error("Full data synchronization failed", error=str(e))
            raise