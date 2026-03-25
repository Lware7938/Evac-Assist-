"""
EcoGuard FastAPI Application
Main entry point with all routers, middleware, and lifecycle hooks.
Enterprise-grade: RBAC, multi-tenant isolation, SOC 2 compliance, rate limiting.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app.config import get_settings
from app.database import create_tables
from app.middleware.security import (
    SecurityHeadersMiddleware,
    RateLimitMiddleware,
    RequestLoggingMiddleware,
)
from app.api.routes import (
    buildings, audits, energy_star, carbon, ecm,
    reports, risk, esg, byod, bms, mv, grants, auth
)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle: startup & shutdown."""
    await create_tables()
    yield
    # Cleanup on shutdown


app = FastAPI(
    title="EcoGuard Energy Management Platform",
    description=(
        "Enterprise building energy auditing, carbon accounting, ESG reporting, "
        "and BEPS compliance platform. Multi-tenant SaaS with RBAC, SOC 2 compliance, "
        "and audit-grade data provenance. Supports ASHRAE Level 1/2/3 audits, "
        "ENERGY STAR Portfolio Manager integration, Scope 1 & 2 carbon accounting "
        "(GHG Protocol), ECM recommendations with ROI analysis, and GRI/SASB ESG reports."
    ),
    version="1.1.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# ── MIDDLEWARE STACK (order matters — outermost first) ────────────────────────
# 1. Security headers on every response
app.add_middleware(SecurityHeadersMiddleware)

# 2. Rate limiting (before processing)
app.add_middleware(RateLimitMiddleware)

# 3. Request logging (SOC 2 audit trail)
app.add_middleware(RequestLoggingMiddleware)

# 4. CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=[
        "X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset",
        "X-Request-Duration-Ms",
    ],
)

# 5. GZip compression for responses > 1KB
app.add_middleware(GZipMiddleware, minimum_size=1000)

# ── ROUTERS ──────────────────────────────────────────────────────────────────
API_PREFIX = "/api/v1"

# Auth & admin (public login endpoint + protected management)
app.include_router(auth.router, prefix=f"{API_PREFIX}/auth", tags=["Authentication & RBAC"])

# Core modules
app.include_router(buildings.router, prefix=f"{API_PREFIX}/buildings", tags=["Buildings"])
app.include_router(audits.router, prefix=f"{API_PREFIX}/audits", tags=["BEPS Audits"])
app.include_router(energy_star.router, prefix=f"{API_PREFIX}/energy-star", tags=["ENERGY STAR"])
app.include_router(carbon.router, prefix=f"{API_PREFIX}/carbon", tags=["Carbon Accounting"])
app.include_router(ecm.router, prefix=f"{API_PREFIX}/ecm", tags=["ECM Recommendations"])
app.include_router(reports.router, prefix=f"{API_PREFIX}/reports", tags=["Report Generator"])
app.include_router(risk.router, prefix=f"{API_PREFIX}/risk", tags=["Risk Scoring"])
app.include_router(esg.router, prefix=f"{API_PREFIX}/esg", tags=["ESG Reporting"])
app.include_router(byod.router, prefix=f"{API_PREFIX}/byod", tags=["BYOD Portal"])
app.include_router(bms.router, prefix=f"{API_PREFIX}/bms", tags=["BMS Integration"])
app.include_router(mv.router, prefix=f"{API_PREFIX}/mv", tags=["Measurement & Verification"])
app.include_router(grants.router, prefix=f"{API_PREFIX}/grants", tags=["Grant Tracker"])


@app.get("/", tags=["Health"])
async def root():
    return {
        "name": "EcoGuard Energy Management Platform",
        "version": "1.1.0",
        "status": "operational",
        "architecture": "multi-tenant SaaS",
        "security": ["RBAC", "JWT Auth", "SOC 2 Pathway", "Encryption at Rest", "Rate Limiting"],
        "modules": [
            "Authentication & RBAC (admin, auditor, fellow, building owner, PM, viewer)",
            "Multi-Tenant Isolation",
            "BEPS Audit (ASHRAE Level 1/2/3)",
            "ENERGY STAR Portfolio Manager Integration",
            "Scope 1 & 2 Carbon Accounting (GHG Protocol)",
            "ECM Recommendation Engine",
            "Professional Report Generator (PDF/DOCX)",
            "Data Freshness & Audit-Grade Provenance",
            "Composite Risk Scoring",
            "ESG Reporting (GRI 2021, SASB Real Estate)",
            "BYOD Upload Portal",
            "BMS Integration (BACnet/Modbus)",
            "IPMVP Measurement & Verification",
            "Grant Tracker (MEA C&I FY27, MCGB TA, FEMA STORM Act)",
        ],
        "docs": "/api/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint for uptime monitoring and load balancers.
    Returns database and Redis connectivity status.
    """
    import datetime as dt
    health = {
        "status": "healthy",
        "timestamp": dt.datetime.utcnow().isoformat(),
        "version": "1.1.0",
        "checks": {},
    }

    # Database check
    try:
        from app.database import engine
        async with engine.connect() as conn:
            await conn.execute(__import__("sqlalchemy").text("SELECT 1"))
        health["checks"]["database"] = "ok"
    except Exception as e:
        health["checks"]["database"] = f"error: {str(e)[:100]}"
        health["status"] = "degraded"

    # Redis check
    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(settings.REDIS_URL)
        await r.ping()
        await r.aclose()
        health["checks"]["redis"] = "ok"
    except Exception:
        health["checks"]["redis"] = "unavailable"

    return health


@app.get("/metrics", tags=["Monitoring"])
async def prometheus_metrics():
    """
    Basic Prometheus-compatible metrics endpoint.
    Production: use prometheus-fastapi-instrumentator for full metrics.
    """
    return {
        "up": 1,
        "info": {
            "app": "ecoguard",
            "version": "1.1.0",
        },
    }
