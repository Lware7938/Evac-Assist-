"""
EcoGuard Application Configuration
Centralizes all environment-based settings for the platform.
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "EcoGuard"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/ecoguard"
    DATABASE_POOL_SIZE: int = 10
    DATABASE_MAX_OVERFLOW: int = 20

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # ENERGY STAR Portfolio Manager
    ENERGY_STAR_API_URL: str = "https://portfoliomanager.energystar.gov/ws"
    ENERGY_STAR_USERNAME: Optional[str] = None
    ENERGY_STAR_PASSWORD: Optional[str] = None

    # AI Providers
    OPENAI_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    AI_MODEL: str = "claude-sonnet-4-6"

    # EPA eGRID
    EGRID_DATA_PATH: str = "./data/egrid2022_subregion_emissions.csv"

    # Report Generation
    REPORTS_OUTPUT_DIR: str = "./reports"
    COMPANY_LOGO_PATH: Optional[str] = None
    COMPANY_NAME: str = "EcoGuard Analytics"

    # Utility Rebate APIs
    DSIRE_API_KEY: Optional[str] = None      # Database of State Incentives for Renewables & Efficiency
    EMPOWER_MD_API_URL: str = "https://www.bge.com/api/empower"

    # BMS Protocol
    BACNET_BBMD_ADDRESS: Optional[str] = None
    MODBUS_DEFAULT_PORT: int = 502

    # Data Freshness Thresholds (seconds)
    LIVE_DATA_MAX_AGE: int = 300         # 5 minutes = LIVE
    CACHED_DATA_MAX_AGE: int = 86400     # 24 hours = CACHED
    # Beyond 24 hours = ESTIMATED

    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # File Upload
    MAX_UPLOAD_SIZE_MB: int = 50
    UPLOAD_DIR: str = "./uploads"

    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "https://ecoguard.app"]

    # ── SECURITY & SOC 2 ─────────────────────────────────────────────────
    # Rate limiting
    RATE_LIMIT_DEFAULT_RPM: int = 200       # requests per minute (general)
    RATE_LIMIT_AUTH_RPM: int = 10           # login attempts per minute
    RATE_LIMIT_UPLOAD_RPM: int = 20         # uploads per minute

    # Account lockout
    MAX_FAILED_LOGIN_ATTEMPTS: int = 5
    LOCKOUT_DURATION_MINUTES: int = 15

    # Session
    SESSION_MAX_AGE_HOURS: int = 24
    MAX_CONCURRENT_SESSIONS: int = 5

    # Encryption at rest
    ENCRYPTION_KEY: Optional[str] = None     # AES key for field-level encryption
    KMS_KEY_ID: Optional[str] = None         # AWS/GCP KMS key ARN for production

    # Backup & disaster recovery
    BACKUP_ENABLED: bool = True
    BACKUP_SCHEDULE_CRON: str = "0 2 * * *"  # Daily at 2 AM
    BACKUP_RETENTION_DAYS: int = 90
    BACKUP_S3_BUCKET: Optional[str] = None
    BACKUP_ENCRYPTION_KEY: Optional[str] = None

    # Monitoring & alerting
    SENTRY_DSN: Optional[str] = None
    PROMETHEUS_ENABLED: bool = True
    HEALTH_CHECK_INTERVAL_SECONDS: int = 30

    # Performance (concurrent users: 6+ GridHack teams, 30+ fellows)
    WORKER_CONCURRENCY: int = 8
    DB_STATEMENT_TIMEOUT_MS: int = 30000     # 30s max query time
    MAX_CONCURRENT_UPLOADS: int = 50

    # Google Cloud (optional)
    GCP_PROJECT_ID: Optional[str] = None
    GCP_STORAGE_BUCKET: Optional[str] = None
    GCP_KMS_KEYRING: Optional[str] = None

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()
