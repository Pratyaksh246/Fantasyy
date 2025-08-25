from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from contextlib import asynccontextmanager
import structlog
import uvicorn

from app.core.config import settings
from app.api.router import api_router
from app.core.database import init_db


logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Starting up Fantasy Football API")
    await init_db()
    yield
    # Shutdown
    logger.info("Shutting down Fantasy Football API")


app = FastAPI(
    title="Fantasy Football API",
    description="On-chain fantasy football platform with market-based trading",
    version="1.0.0",
    docs_url="/docs" if settings.ENV != "production" else None,
    redoc_url="/redoc" if settings.ENV != "production" else None,
    lifespan=lifespan,
)

# Middleware
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(api_router, prefix="/api")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "1.0.0",
        "environment": settings.ENV,
    }


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Fantasy Football API",
        "version": "1.0.0",
        "docs": "/docs" if settings.ENV != "production" else None,
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENV == "development",
        log_level="info",
    )