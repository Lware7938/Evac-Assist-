"""
EcoGuard FastAPI Application
Main entry point with all routers, middleware, and lifecycle hooks.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.config import get_settings
from app.database import create_tables
from app.api.routes import (
    buildings, audits, energy_star, carbon, ecm,
    reports, risk, esg, byod, bms, mv, grants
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
        "and BEPS compliance platform. Supports ASHRAE Level 1/2/3 audits, "
        "ENERGY STAR Portfolio Manager integration, Scope 1 & 2 carbon accounting "
        "(GHG Protocol), ECM recommendations with ROI analysis, and GRI/SASB ESG reports."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Routers
API_PREFIX = "/api/v1"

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
        "version": "1.0.0",
        "status": "operational",
        "modules": [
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
    return {"status": "healthy", "timestamp": __import__("datetime").datetime.utcnow().isoformat()}
