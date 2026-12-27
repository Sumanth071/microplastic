# Enhanced Object Detection & Multi-Scale Boundary-Aware Semantic Segmentation Framework for Microplastic Analysis

Full-stack, database-driven academic research platform for identifying, localizing, segmenting, and analyzing **Spheres, Fragments, Fibres, Films, and Foams** in microscopic images.

## Architecture Overview

- **Frontend**: React 18 + TypeScript + Vite + Tailwind CSS + Recharts + Axios + Lucide Icons
- **Backend**: FastAPI + SQLAlchemy 2.0 + Alembic + Pydantic v2 + PyJWT + bcrypt
- **Database**: PostgreSQL 16 (configured in `docker-compose.yml` & `.env.example`, with zero-setup SQLite fallback for local development without a Postgres server)
- **AI / Computer Vision**:
  - **Object Detection**: Modular Ultralytics YOLO adapter (`backend/app/ml/detection/yolo_detector.py`)
  - **Semantic Segmentation**: True PyTorch **MNv4-Conv-M-FPN** architecture with **P2 high-resolution feature extraction**, **multi-scale FPN fusion**, **boundary-aware auxiliary head**, **Boundary-Aware Dice+CE+Edge loss**, and **class-aware augmentation** (`backend/app/ml/segmentation/`)
  - **Evaluation**: Ground-truth-only metrics calculator (`Precision, Recall, F1, mAP@0.5, mAP@0.5:0.95, mIoU, Dice, Boundary F1, Confusion Matrix`) — strictly reports `NOT EVALUATED` when ground truth is absent
- **Background Jobs**: Celery + Redis worker (`backend/app/workers/job_runner.py`) with automatic in-process ThreadPool fallback for single-node local execution
- **Scientific Reporting**: ReportLab PDF reports with embedded Matplotlib charts, 2×2 visual comparison grid, calibration indicators, and CSV exports

## Consistent Segmentation Color Legend

| Class | Color | Hex |
| --- | --- | --- |
| Sphere | Red | `#EF4444` |
| Fragment | Blue | `#3B82F6` |
| Fibre | Yellow | `#EAB308` |
| Film | Green | `#22C55E` |
| Foam | Purple | `#A855F7` |
| Background | Black | `#000000` |

## Local Development Accounts (5 RBAC Roles)

| Role | Email | Password |
| --- | --- | --- |
| **Super Admin** | `admin@microplastic.lab` | `AdminLab@2026!` |
| **Laboratory Admin** | `labadmin@microplastic.lab` | `LabAdmin@2026!` |
| **Researcher** | `researcher@microplastic.lab` | `Research@2026!` |
| **Lab Technician** | `technician@microplastic.lab` | `TechLab@2026!` |
| **Viewer** | `viewer@microplastic.lab` | `Viewer@2026!` |

## Quick Start (Local)

### 1. Backend
```powershell
cd backend
..\.venv\Scripts\python.exe -m alembic upgrade head
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8008
```
- API Docs (Swagger UI): http://localhost:8008/docs
- Health Check: http://localhost:8008/api/health

### 2. Frontend
```powershell
cd frontend
npm run dev
```
- Web Application: http://localhost:5178

## Docker Compose (PostgreSQL + Redis + Celery Worker + Nginx)

```bash
cp .env.example .env
docker compose up --build
```
- Frontend: http://localhost:3000
- Backend API & Swagger: http://localhost:8000/docs

## Quick Demo Mode vs Live AI Analysis Mode

Use the prominent header toggle to switch between modes at any time:

- **QUICK DEMO MODE**:
  - Automatically seeds **12 synthetic microscopic samples** covering Spheres, Fragments, Fibres, Films, Foams, and Mixed samples in `demo_datasets`.
  - Precomputed detections, segmentation masks, overlays, and morphometrics are stored strictly separate from live records and unmistakably labeled **`DEMO DATA`**.
  - Supports instant `RUN DEMO ANALYSIS`, downloadable PDF reports, CSV exports, and `Reset & Reload Demo Data` (Super Admin).
- **LIVE AI ANALYSIS MODE**:
  - Never fabricates predictions and never silently falls back to demo mode.
  - Displays **`MODEL NOT CONFIGURED`** until trained weights are placed and installed.

### Enabling Live Trained Weights

1. Install optional ML packages:
   ```powershell
   uv pip install --python .\.venv\Scripts\python.exe -r backend/requirements-ml.txt
   ```
2. Place trained model weights:
   - YOLO Detection: `ml_models/detection/best.pt`
   - MNv4-Conv-M-FPN Segmentation: `ml_models/segmentation/mnv4_conv_m_fpn_best.pth`
3. Alternatively, update custom weight paths directly inside the UI under **Settings → AI Model Configurations** (no frontend code change required).

## Automated Testing

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_api_e2e.py -v
```

## Project Structure

```
microplastic-analysis/
├── frontend/          # React + TypeScript + Vite + Tailwind + Recharts
├── backend/
│   ├── alembic/       # Database migrations (PostgreSQL & SQLite)
│   └── app/
│       ├── api/routes/    # Auth, Users, Labs, Projects, Samples, Images, AI, Demo, Analytics, Reports, Audit
│       ├── core/          # Settings, bcrypt/JWT security, RBAC constants & deps
│       ├── database/      # SQLAlchemy 2.0 session & Base
│       ├── models/        # 18 relational ORM tables
│       ├── schemas/       # Pydantic v2 request/response schemas
│       ├── services/      # Audit logger, Quick Demo generator, idempotent DB seeder
│       ├── ml/            # YOLO adapter, MNv4-Conv-M-FPN PyTorch model, augmentation, evaluator
│       ├── workers/       # Celery + Redis + ThreadPool fallback job runner
│       └── reports/       # ReportLab scientific PDF & CSV generator
├── ml_models/         # Drop trained .pt / .pth weights here
├── datasets/          # Auto-seeded demo assets + training/validation folders
├── storage/           # uploads/, processed/, masks/, reports/
├── tests/             # End-to-end pytest suite
├── docker-compose.yml
├── .env.example
└── README.md
```
