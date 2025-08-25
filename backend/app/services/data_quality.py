from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.core.database import get_sync_session
from app.models import Player, Team, Round
from app.services.data_ingestion import DataIngestionService
import structlog

logger = structlog.get_logger()

class DataQualityMonitor:
    """Monitors data quality and freshness"""
    
    def __init__(self):
        self.data_service = DataIngestionService()
        
    async def get_data_health_report(self) -> Dict[str, Any]:
        """Generate comprehensive data health report"""
        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "overall_health": "unknown",
            "api_status": {},
            "database_stats": {},
            "data_freshness": {},
            "quality_issues": [],
            "recommendations": []
        }
        
        # Check API health
        api_health = await self.data_service.health_check()
        report["api_status"] = api_health
        
        # Database statistics
        db_stats = self._get_database_statistics()
        report["database_stats"] = db_stats
        
        # Data freshness
        freshness = self._check_data_freshness()
        report["data_freshness"] = freshness
        
        # Quality checks
        quality_issues = self._perform_quality_checks()
        report["quality_issues"] = quality_issues
        
        # Generate recommendations
        recommendations = self._generate_recommendations(api_health, db_stats, freshness, quality_issues)
        report["recommendations"] = recommendations
        
        # Overall health score
        report["overall_health"] = self._calculate_overall_health(api_health, quality_issues, freshness)
        
        return report
    
    def _get_database_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        try:
            with get_sync_session() as db:
                total_players = db.query(func.count(Player.id)).scalar()
                active_players = db.query(func.count(Player.id)).filter(Player.is_active == True).scalar()
                total_teams = db.query(func.count(Team.id)).scalar()
                total_rounds = db.query(func.count(Round.id)).scalar()
                
                # Players with recent stats updates
                one_day_ago = datetime.utcnow() - timedelta(days=1)
                recently_updated = db.query(func.count(Player.id)).filter(
                    Player.updated_at >= one_day_ago
                ).scalar()
            
            return {
                "total_players": total_players,
                "active_players": active_players,
                "total_teams": total_teams,
                "total_rounds": total_rounds,
                "recently_updated_players": recently_updated,
                "update_coverage": (recently_updated / max(total_players, 1)) * 100
            }
        except Exception as e:
            logger.error("Failed to get database statistics", error=str(e))
            return {"error": str(e)}
    
    def _check_data_freshness(self) -> Dict[str, Any]:
        """Check data freshness across different entities"""
        try:
            now = datetime.utcnow()
            
            with get_sync_session() as db:
                # Check player data freshness
                oldest_player_update = db.query(func.min(Player.updated_at)).scalar()
                newest_player_update = db.query(func.max(Player.updated_at)).scalar()
                
                # Check team data freshness
                oldest_team_update = db.query(func.min(Team.updated_at)).scalar()
                newest_team_update = db.query(func.max(Team.updated_at)).scalar()
            
            freshness_data = {
                "players": {
                    "oldest_update": oldest_player_update.isoformat() if oldest_player_update else None,
                    "newest_update": newest_player_update.isoformat() if newest_player_update else None,
                    "age_hours": (now - newest_player_update).total_seconds() / 3600 if newest_player_update else None
                },
                "teams": {
                    "oldest_update": oldest_team_update.isoformat() if oldest_team_update else None,
                    "newest_update": newest_team_update.isoformat() if newest_team_update else None,
                    "age_hours": (now - newest_team_update).total_seconds() / 3600 if newest_team_update else None
                }
            }
            
            return freshness_data
            
        except Exception as e:
            logger.error("Failed to check data freshness", error=str(e))
            return {"error": str(e)}
    
    def _perform_quality_checks(self) -> List[Dict[str, Any]]:
        """Perform data quality checks"""
        issues = []
        
        try:
            with get_sync_session() as db:
                # Check for players without teams
                players_without_teams = db.query(func.count(Player.id)).filter(
                    Player.team_id.is_(None)
                ).scalar()
                
                if players_without_teams > 0:
                    issues.append({
                        "type": "missing_relationships",
                        "severity": "high",
                        "description": f"{players_without_teams} players without assigned teams",
                        "count": players_without_teams
                    })
                
                # Check for players with zero prices
                players_zero_price = db.query(func.count(Player.id)).filter(
                    Player.current_market_price <= 0
                ).scalar()
                
                if players_zero_price > 0:
                    issues.append({
                        "type": "invalid_pricing",
                        "severity": "medium",
                        "description": f"{players_zero_price} players with zero or negative prices",
                        "count": players_zero_price
                    })
                
                # Check for missing player positions
                players_no_position = db.query(func.count(Player.id)).filter(
                    Player.position.is_(None)
                ).scalar()
                
                if players_no_position > 0:
                    issues.append({
                        "type": "missing_data",
                        "severity": "high", 
                        "description": f"{players_no_position} players without position data",
                        "count": players_no_position
                    })
                
                # Check for stale data (not updated in 7+ days)
                week_ago = datetime.utcnow() - timedelta(days=7)
                stale_players = db.query(func.count(Player.id)).filter(
                    Player.updated_at < week_ago
                ).scalar()
                
                if stale_players > 0:
                    issues.append({
                        "type": "stale_data",
                        "severity": "medium",
                        "description": f"{stale_players} players not updated in 7+ days",
                        "count": stale_players
                    })
                
                # Check for teams without players
                teams_without_players = db.query(Team).outerjoin(Player).filter(
                    Player.id.is_(None)
                ).count()
                
                if teams_without_players > 0:
                    issues.append({
                        "type": "missing_relationships",
                        "severity": "medium",
                        "description": f"{teams_without_players} teams without any players",
                        "count": teams_without_players
                    })
                
        except Exception as e:
            logger.error("Quality checks failed", error=str(e))
            issues.append({
                "type": "system_error",
                "severity": "high",
                "description": f"Quality check system failure: {str(e)}"
            })
        
        return issues
    
    def _generate_recommendations(
        self, 
        api_health: Dict[str, Any], 
        db_stats: Dict[str, Any], 
        freshness: Dict[str, Any],
        quality_issues: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate actionable recommendations"""
        recommendations = []
        
        # API-related recommendations
        if api_health.get("status") == "unhealthy":
            recommendations.append("Check API-FOOTBALL credentials and subscription status")
            recommendations.append("Consider implementing fallback data sources")
        
        # Data freshness recommendations  
        if freshness.get("players", {}).get("age_hours", 0) > 24:
            recommendations.append("Player data is stale (24+ hours) - run data synchronization")
        
        if freshness.get("teams", {}).get("age_hours", 0) > 168:  # 1 week
            recommendations.append("Team data is very stale (1+ week) - run team synchronization")
        
        # Quality issue recommendations
        high_severity_issues = [issue for issue in quality_issues if issue.get("severity") == "high"]
        if high_severity_issues:
            recommendations.append(f"Address {len(high_severity_issues)} high-severity data quality issues immediately")
        
        # Coverage recommendations
        update_coverage = db_stats.get("update_coverage", 0)
        if update_coverage < 50:
            recommendations.append("Low update coverage (<50%) - consider full data resync")
        
        if not recommendations:
            recommendations.append("Data quality looks good - continue regular monitoring")
        
        return recommendations
    
    def _calculate_overall_health(
        self, 
        api_health: Dict[str, Any], 
        quality_issues: List[Dict[str, Any]], 
        freshness: Dict[str, Any]
    ) -> str:
        """Calculate overall health score"""
        score = 100
        
        # API health impact
        if api_health.get("status") == "unhealthy":
            score -= 30
        
        # Quality issues impact
        high_issues = len([i for i in quality_issues if i.get("severity") == "high"])
        medium_issues = len([i for i in quality_issues if i.get("severity") == "medium"])
        
        score -= (high_issues * 20)  # High issues: -20 points each
        score -= (medium_issues * 10)  # Medium issues: -10 points each
        
        # Freshness impact
        player_age = freshness.get("players", {}).get("age_hours", 0)
        if player_age > 48:  # 2+ days
            score -= 20
        elif player_age > 24:  # 1+ day
            score -= 10
        
        # Determine health level
        if score >= 80:
            return "healthy"
        elif score >= 60:
            return "warning"
        else:
            return "critical"
    
    async def get_api_usage_stats(self) -> Dict[str, Any]:
        """Get API usage statistics"""
        try:
            health_data = await self.data_service.health_check()
            
            if health_data.get("status") == "healthy":
                return {
                    "provider": health_data.get("provider", "Unknown"),
                    "requests_today": health_data.get("requests_today", 0),
                    "requests_limit": health_data.get("requests_limit", 1000),
                    "usage_percentage": (health_data.get("requests_today", 0) / max(health_data.get("requests_limit", 1), 1)) * 100,
                    "subscription": health_data.get("subscription", "unknown")
                }
            else:
                return {
                    "status": "unavailable",
                    "error": health_data.get("error", "Unknown error")
                }
                
        except Exception as e:
            logger.error("Failed to get API usage stats", error=str(e))
            return {"error": str(e)}

# Global monitor instance
quality_monitor = DataQualityMonitor()