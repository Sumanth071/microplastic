import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    analysis,
    analytics,
    audit,
    auth,
    demo,
    images,
    models_eval,
    projects,
    reports,
    samples,
    users,
)
from app.core.config import settings
from app.database.session import Base, SessionLocal, engine
import app.models  # noqa: F401
from app.models.analysis import AnalysisJob
from app.services.seed_service import seed_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings.ensure_directories()
    # Create tables if not already migrated (Alembic migrations are also provided for PostgreSQL)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Enhanced Object Detection (YOLO) and Multi-Scale Boundary-Aware Semantic Segmentation "
        "(MNv4-Conv-M-FPN + P2) Framework for Microplastic Analysis in Microscopic Images."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = settings.API_PREFIX
app.include_router(auth.router, prefix=prefix)
app.include_router(users.router, prefix=prefix)
app.include_router(projects.router, prefix=prefix)
app.include_router(samples.router, prefix=prefix)
app.include_router(images.router, prefix=prefix)
app.include_router(analysis.router, prefix=prefix)
app.include_router(demo.router, prefix=prefix)
app.include_router(models_eval.router, prefix=prefix)
app.include_router(analytics.router, prefix=prefix)
app.include_router(reports.router, prefix=prefix)
app.include_router(audit.router, prefix=prefix)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "version": "1.0.0",
        "docs": "/docs",
        "database_engine": settings.database_engine_label,
        "status": "operational",
    }


@app.get(f"{prefix}/health")
def health():
    return {
        "status": "ok",
        "database_engine": settings.database_engine_label,
        "environment": settings.APP_ENV,
    }


@app.websocket("/ws/jobs/{job_id}")
async def job_progress_ws(websocket: WebSocket, job_id: int):
    await websocket.accept()
    try:
        for _ in range(120):
            db = SessionLocal()
            try:
                job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
                if not job:
                    await websocket.send_json({"error": "Job not found"})
                    break
                payload = {
                    "id": job.id,
                    "status": job.status,
                    "progress_percent": job.progress_percent,
                    "current_step": job.current_step,
                    "error_message": job.error_message,
                }
                await websocket.send_json(payload)
                if job.status in ("completed", "failed", "model_not_configured"):
                    break
            finally:
                db.close()
            await asyncio.sleep(0.8)
    except WebSocketDisconnect:
        pass
