from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Dict, Any
from app.core.database import get_db
from app.services.data_ingestion import DataIngestionService
from app.services.scheduler import scheduler
from app.services.data_quality import quality_monitor
import structlog

logger = structlog.get_logger()

router = APIRouter()
data_service = DataIngestionService()

@router.get("/health")
async def data_provider_health() -> Dict[str, Any]:
    """Check data provider health and API status"""
    try:
        health_data = await data_service.health_check()
        return {
            "status": "ok",
            "data_provider": health_data
        }
    except Exception as e:
        logger.error("Data provider health check failed", error=str(e))
        raise HTTPException(status_code=503, detail="Data provider unavailable")

@router.post("/sync/teams")
async def sync_teams(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Sync teams from external data provider"""
    try:
        background_tasks.add_task(data_service.sync_teams, db)
        return {"message": "Team synchronization started"}
    except Exception as e:
        logger.error("Team sync failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to start team synchronization")

@router.post("/sync/players") 
async def sync_players(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Sync players from external data provider"""
    try:
        background_tasks.add_task(data_service.sync_players, db)
        return {"message": "Player synchronization started"}
    except Exception as e:
        logger.error("Player sync failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to start player synchronization")

@router.post("/sync/full")
async def full_sync(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Run full data synchronization (teams + players)"""
    try:
        background_tasks.add_task(data_service.run_full_sync, db)
        return {"message": "Full data synchronization started"}
    except Exception as e:
        logger.error("Full sync failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to start full synchronization")

@router.post("/update/live-scores")
async def update_live_scores(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Update live match scores and player performances"""
    try:
        background_tasks.add_task(data_service.update_live_scores, db)
        return {"message": "Live score update started"}
    except Exception as e:
        logger.error("Live score update failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to start live score update")

@router.post("/process/finished-matches/{gameweek}")
async def process_finished_matches(
    gameweek: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
) -> Dict[str, str]:
    """Process finished matches for a specific gameweek"""
    try:
        background_tasks.add_task(data_service.process_finished_matches, db, gameweek)
        return {"message": f"Processing finished matches for gameweek {gameweek}"}
    except Exception as e:
        logger.error("Process finished matches failed", error=str(e), gameweek=gameweek)
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to process finished matches for gameweek {gameweek}"
        )

@router.post("/scheduler/start")
async def start_scheduler() -> Dict[str, str]:
    """Start automated data ingestion scheduler"""
    try:
        await scheduler.start_scheduler()
        return {"message": "Data ingestion scheduler started"}
    except Exception as e:
        logger.error("Failed to start scheduler", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to start data scheduler")

@router.post("/scheduler/stop")
async def stop_scheduler() -> Dict[str, str]:
    """Stop automated data ingestion scheduler"""
    try:
        await scheduler.stop_scheduler()
        return {"message": "Data ingestion scheduler stopped"}
    except Exception as e:
        logger.error("Failed to stop scheduler", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to stop data scheduler")

@router.get("/scheduler/status")
async def scheduler_status() -> Dict[str, Any]:
    """Get scheduler status"""
    return {
        "status": "running" if scheduler.is_running else "stopped",
        "tasks": list(scheduler.tasks.keys())
    }

@router.post("/finalize-gameweek/{gameweek}")
async def finalize_gameweek(gameweek: int) -> Dict[str, str]:
    """Manually trigger gameweek finalization"""
    try:
        await scheduler.trigger_gameweek_finalization(gameweek)
        return {"message": f"Gameweek {gameweek} finalization completed"}
    except Exception as e:
        logger.error("Gameweek finalization failed", error=str(e), gameweek=gameweek)
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to finalize gameweek {gameweek}"
        )

@router.get("/quality/report")
async def data_quality_report() -> Dict[str, Any]:
    """Get comprehensive data quality report"""
    try:
        report = await quality_monitor.get_data_health_report()
        return report
    except Exception as e:
        logger.error("Data quality report failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to generate data quality report")

@router.get("/quality/api-usage")
async def api_usage_stats() -> Dict[str, Any]:
    """Get API usage statistics"""
    try:
        stats = await quality_monitor.get_api_usage_stats()
        return stats
    except Exception as e:
        logger.error("API usage stats failed", error=str(e))
        raise HTTPException(status_code=500, detail="Failed to get API usage statistics")