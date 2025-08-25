from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List, Optional
from pydantic import Field
import os


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        case_sensitive=True,
        env_file=".env",
        extra="ignore"
    )
    # App
    ENV: str = Field(default="development", env="ENVIRONMENT")
    DEBUG: bool = Field(default=True, env="DEBUG")
    SECRET_KEY: str = Field(default="dev-secret-key", env="SECRET_KEY")
    
    # Database
    DATABASE_URL: str = Field(
        default="sqlite+aiosqlite:///./fantasy_football.db",
        env="DATABASE_URL"
    )
    
    # Redis
    REDIS_URL: str = Field(default="redis://localhost:6379/0", env="REDIS_URL")
    
    # CORS
    ALLOWED_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "http://127.0.0.1:3000"],
        env="ALLOWED_ORIGINS"
    )
    
    # Blockchain
    RPC_URL: str = Field(default="http://localhost:8545", env="RPC_URL")
    CHAIN_ID: int = Field(default=31337, env="CHAIN_ID")
    
    # External APIs
    STATS_API_KEY: str = Field(default="", env="STATS_API_KEY")
    BACKUP_STATS_API_KEY: str = Field(default="", env="BACKUP_STATS_API_KEY")
    API_FOOTBALL_KEY: str = Field(default="", env="API_FOOTBALL_KEY")
    
    # Oracle
    ORACLE_SIGNER_PRIVATE_KEY: str = Field(default="", env="ORACLE_SIGNER_PRIVATE_KEY")
    
    # Router
    ROUTER_EXECUTOR_PRIVATE_KEY: str = Field(default="", env="ROUTER_EXECUTOR_PRIVATE_KEY")
    
    # AMM SDK
    UNISWAP_V3_FACTORY: str = Field(default="", env="UNISWAP_V3_FACTORY")
    UNISWAP_V3_ROUTER: str = Field(default="", env="UNISWAP_V3_ROUTER")
    
    # Contract Addresses
    PORTFOLIO_VAULT_ADDRESS: str = Field(default="", env="PORTFOLIO_VAULT_ADDRESS")
    CONTEST_COMMIT_ADDRESS: str = Field(default="", env="CONTEST_COMMIT_ADDRESS")
    PAYOUT_ENGINE_ADDRESS: str = Field(default="", env="PAYOUT_ENGINE_ADDRESS")
    SETTLEMENT_ROUTER_ADDRESS: str = Field(default="", env="SETTLEMENT_ROUTER_ADDRESS")
    
    # Token Configuration
    USDC_ADDRESS: str = Field(default="", env="USDC_ADDRESS")
    ALLOWED_TOKENS: List[str] = Field(default=[], env="ALLOWED_TOKENS")
    
    # Scoring Parameters
    OWNERSHIP_REF: float = Field(default=0.15, env="OWNERSHIP_REF")
    OWNERSHIP_THETA: float = Field(default=1.4, env="OWNERSHIP_THETA")
    CREDITS_REF: int = Field(default=100, env="CREDITS_REF")
    
    # Index Parameters
    FORM_WINDOW: int = Field(default=10, env="FORM_WINDOW")
    FORM_ALPHA: float = Field(default=0.08, env="FORM_ALPHA")
    FORM_BETA: float = Field(default=0.05, env="FORM_BETA")
    FORM_LAMBDA: float = Field(default=0.30, env="FORM_LAMBDA")
    
    # Fee Parameters
    PROTOCOL_FEE: float = Field(default=0.003, env="PROTOCOL_FEE")  # 0.3%
    IMPACT_FEE_BASE: float = Field(default=0.003, env="IMPACT_FEE_BASE")
    IMPACT_FEE_MAX: float = Field(default=0.0075, env="IMPACT_FEE_MAX")
    BASIS_FEE_THRESHOLD: float = Field(default=0.02, env="BASIS_FEE_THRESHOLD")
    
    # Timing
    LINEUP_LOCK_MINUTES: int = Field(default=10, env="LINEUP_LOCK_MINUTES")
    STATS_FINALIZATION_MINUTES: int = Field(default=15, env="STATS_FINALIZATION_MINUTES")
    CLAIM_WINDOW_HOURS: int = Field(default=24, env="CLAIM_WINDOW_HOURS")


settings = Settings()