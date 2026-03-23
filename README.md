# EcoGuard Energy Management Platform

Enterprise building energy auditing, carbon accounting, ESG reporting, and BEPS compliance platform.

## Features Implemented (Roadmap §4.2 + §4.3)

### 4.2 IMPROVE — Enhanced Existing Features

| Feature | Implementation |
|---|---|
| **BEPS Audit Module** | ASHRAE Level 1/2/3 templates, Green Button CSV/XML parsing, ECM recommendation engine, PDF/DOCX report generation, ENERGY STAR benchmarking |
| **Data Freshness System** | LIVE/CACHED/ESTIMATED tiers + full audit-grade provenance tracking: API name, endpoint, file hash, transformation log, raw snapshot, quality score (0–100) |
| **Composite Risk Scoring** | 6-factor weighted methodology (UMBC/bwtech peer review partnership), animated gauge, sub-score breakdown, citable methodology documentation |
| **ESG Reporting** | GRI 302 (Energy) + GRI 305 (Emissions) + SASB Real Estate metrics + Scope 1+2 calculator + AI narrative generation (Claude AI) |
| **BYOD Portal** | Guided upload wizard, auto-format detection, auto-column mapping, schema validation, gap analysis, progress tracking, value-exchange messaging |

### 4.3 ADD — New Features

| Feature | Priority | Implementation |
|---|---|---|
| **ENERGY STAR Portfolio Manager** | Critical | Full REST+XML API client: create properties, add meters, upload consumption, sync scores, benchmarking comparison |
| **Scope 1 & 2 Carbon Accounting** | Critical | GHG Protocol Corporate Standard, EPA eGRID 2022 subregional EFs, all combustion sources, market-based Scope 2, GRI 305 output |
| **ECM Recommendation Engine** | High | 10+ ECM templates, ROI/NPV/IRR calculations, EmPOWER Maryland + IRA rebate matching, BEPS compliance impact, IPMVP M&V option assignment |
| **Professional Report Generator** | High | Branded PDF (ReportLab) + DOCX (python-docx): audit reports, ESG summaries, ECM tables, AI narratives |
| **BMS Protocol Integration** | Medium | BACnet/IP (read-only, bacpypes3) + Modbus TCP (read-only, pymodbus) + LonWorks (stub), scheduled polling, EnergyRecord ingestion |
| **ML-Powered M&V** | Medium | IPMVP Option A/B/C/D framework, baseline regression tracking, verified savings calculation, utility rebate qualification |

---

## Architecture

```
ecoguard/
├── backend/               # Python 3.11 + FastAPI
│   ├── app/
│   │   ├── models/        # SQLAlchemy async models
│   │   │   ├── building.py
│   │   │   ├── audit.py   # ASHRAE audit records
│   │   │   ├── energy.py  # EnergyRecord + provenance
│   │   │   ├── carbon.py  # Scope 1/2 + eGRID
│   │   │   ├── ecm.py     # ECM + M&V records
│   │   │   └── risk.py    # Risk scores + ESG + BMS
│   │   ├── services/      # Business logic
│   │   │   ├── beps_audit.py
│   │   │   ├── energy_star.py
│   │   │   ├── carbon_accounting.py
│   │   │   ├── ecm_engine.py
│   │   │   ├── report_generator.py
│   │   │   ├── data_freshness.py
│   │   │   ├── risk_scoring.py
│   │   │   ├── esg_reporting.py
│   │   │   ├── byod_portal.py
│   │   │   └── bms_integration.py
│   │   └── api/routes/    # FastAPI routers (11 modules)
│   └── requirements.txt
├── frontend/              # React 18 + Tailwind
│   └── src/pages/         # 10 module UIs
├── docker-compose.yml
└── .env.example
```

## Quick Start

### With Docker (recommended)
```bash
cp .env.example .env
# Edit .env with your API keys

docker-compose up -d
# API: http://localhost:8000/api/docs
# Frontend: http://localhost:3000
```

### Manual Setup
```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp ../.env.example ../.env
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
npm start
```

## API Documentation

Interactive API docs: `http://localhost:8000/api/docs`

### Key Endpoints

| Module | Endpoint | Description |
|---|---|---|
| Buildings | `POST /api/v1/buildings/` | Create building |
| BEPS Audit | `GET /api/v1/audits/templates/{level}` | ASHRAE template |
| BEPS Audit | `POST /api/v1/audits/{id}/beps-assessment` | Run BEPS check |
| ENERGY STAR | `POST /api/v1/energy-star/sync-score/{id}` | Sync PM score |
| Carbon | `POST /api/v1/carbon/calculate` | Scope 1+2 calc |
| ECM | `POST /api/v1/ecm/generate` | Generate ECMs |
| Reports | `POST /api/v1/reports/audit` | Generate PDF/DOCX |
| Risk | `POST /api/v1/risk/calculate` | Score building |
| ESG | `POST /api/v1/esg/generate` | Generate ESG report |
| BYOD | `POST /api/v1/byod/upload/{building_id}` | Upload bills |
| BMS | `POST /api/v1/bms/modbus` | Add Modbus conn |
| M&V | `POST /api/v1/mv/` | Create M&V record |

## Standards & Compliance

- **ASHRAE Standard 211-2018** — Commercial Building Energy Audits
- **GHG Protocol Corporate Standard (2015)** — Scope 1 & 2 methodology
- **EPA eGRID 2022** — Subregional electricity emission factors
- **GRI Standards 2021** — GRI 302 (Energy) + GRI 305 (Emissions)
- **SASB Real Estate Standard (2018)** — RE-410 Environmental metrics
- **IPMVP (2022)** — Options A/B/C/D for M&V
- **NAESB ESPI** — Green Button Connect and CSV formats
- **ENERGY STAR Portfolio Manager Web Services** — REST+XML API
