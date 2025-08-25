import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.data_ingestion import DataIngestionService
from app.models import Round
import structlog

logger = structlog.get_logger()

class DataScheduler:
    """Manages scheduled data ingestion tasks"""
    
    def __init__(self):
        self.data_service = DataIngestionService()
        self.is_running = False
        self.tasks: Dict[str, asyncio.Task] = {}
        
    async def start_scheduler(self):
        """Start all scheduled tasks"""
        if self.is_running:
            logger.warning("Scheduler already running")
            return
            
        self.is_running = True
        logger.info("Starting data scheduler")
        
        # Schedule different types of data ingestion
        self.tasks["live_updates"] = asyncio.create_task(self._live_score_updater())
        self.tasks["daily_sync"] = asyncio.create_task(self._daily_data_sync())
        self.tasks["health_monitor"] = asyncio.create_task(self._health_monitor())
        
    async def stop_scheduler(self):
        """Stop all scheduled tasks"""
        self.is_running = False
        logger.info("Stopping data scheduler")
        
        for task_name, task in self.tasks.items():
            if not task.done():
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    logger.info(f"Task {task_name} cancelled")
        
        self.tasks.clear()
    
    async def _live_score_updater(self):
        """Update live scores every 30 seconds during active match periods"""
        while self.is_running:
            try:
                # Check if matches are currently live
                async for db in get_db():
                    current_round = db.query(Round).filter(
                        Round.status == "LIVE"
                    ).first()
                    
                    if current_round:
                        logger.info("Updating live scores")
                        await self.data_service.update_live_scores(db)
                    
                # Wait 30 seconds before next update
                await asyncio.sleep(30)
                
            except Exception as e:
                logger.error("Live score update failed", error=str(e))
                await asyncio.sleep(60)  # Wait longer on error
    
    async def _daily_data_sync(self):
        """Sync teams and players data once per day"""
        while self.is_running:
            try:
                now = datetime.utcnow()
                
                # Run at 2 AM UTC daily
                if now.hour == 2 and now.minute < 30:
                    logger.info("Running daily data synchronization")
                    
                    async for db in get_db():
                        await self.data_service.run_full_sync(db)
                        
                    # Wait 30 minutes to avoid running multiple times
                    await asyncio.sleep(1800)
                else:
                    # Check every hour
                    await asyncio.sleep(3600)
                    
            except Exception as e:
                logger.error("Daily data sync failed", error=str(e))
                await asyncio.sleep(3600)
    
    async def _health_monitor(self):
        """Monitor data provider health every 5 minutes"""
        while self.is_running:
            try:
                health_data = await self.data_service.health_check()
                
                if health_data.get("status") == "unhealthy":
                    logger.warning("Data provider unhealthy", health=health_data)
                else:
                    logger.debug("Data provider healthy", health=health_data)
                
                await asyncio.sleep(300)  # 5 minutes
                
            except Exception as e:
                logger.error("Health monitor failed", error=str(e))
                await asyncio.sleep(300)
    
    async def trigger_gameweek_finalization(self, gameweek: int):
        """Manually trigger gameweek finalization"""
        try:
            logger.info("Triggering gameweek finalization", gameweek=gameweek)
            
            async for db in get_db():
                await self.data_service.process_finished_matches(db, gameweek)
                
            logger.info("Gameweek finalization completed", gameweek=gameweek)
            
        except Exception as e:
            logger.error("Gameweek finalization failed", error=str(e), gameweek=gameweek)
            raise

# Global scheduler instance
scheduler = DataScheduler()