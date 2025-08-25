from fastapi import APIRouter
from app.api.endpoints import auth, players, lineups, rounds, portfolio, live, data

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["authentication"])
api_router.include_router(players.router, prefix="/players", tags=["players"])
api_router.include_router(rounds.router, prefix="/rounds", tags=["rounds"])
api_router.include_router(lineups.router, prefix="/lineups", tags=["lineups"])
api_router.include_router(portfolio.router, prefix="/portfolio", tags=["portfolio"])
api_router.include_router(live.router, prefix="/live", tags=["live"])
api_router.include_router(data.router, prefix="/data", tags=["data-management"])