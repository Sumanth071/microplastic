from collections import defaultdict
from datetime import datetime
from typing import Dict, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.constants import CLASS_COLORS_HEX, PARTICLE_CLASSES, ROLE_SUPER_ADMIN
from app.core.deps import require_permission
from app.database.session import get_db
from app.models.analysis import AnalysisJob, AnalysisMetric, DetectedParticle, DetectionResult
from app.models.auth import User
from app.models.research import MicroscopicImage, ResearchProject, Sample
from app.models.system import DemoDataset, DemoResult

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/dashboard")
def get_dashboard_stats(
    mode: str = Query("live", pattern="^(live|demo|all)$"),
    project_id: Optional[int] = None,
    sample_id: Optional[int] = None,
    category: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status"),
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
):
    is_super = current_user.role.name == ROLE_SUPER_ADMIN
    lab_filter = None if is_super else current_user.laboratory_id

    proj_q = db.query(ResearchProject).filter(ResearchProject.is_deleted == False)  # noqa: E712
    samp_q = db.query(Sample).filter(Sample.is_deleted == False)  # noqa: E712
    img_q = db.query(MicroscopicImage).filter(MicroscopicImage.is_deleted == False)  # noqa: E712
    job_q = db.query(AnalysisJob).filter(AnalysisJob.is_deleted == False)  # noqa: E712
    user_q = db.query(User).filter(User.is_deleted == False)  # noqa: E712

    if lab_filter is not None:
        proj_q = proj_q.filter(ResearchProject.laboratory_id == lab_filter)
        samp_q = samp_q.filter(Sample.laboratory_id == lab_filter)
        img_q = img_q.filter(MicroscopicImage.laboratory_id == lab_filter)
        job_q = job_q.filter(AnalysisJob.laboratory_id == lab_filter)
        user_q = user_q.filter(User.laboratory_id == lab_filter)

    if project_id:
        samp_q = samp_q.filter(Sample.project_id == project_id)
        img_q = img_q.filter(MicroscopicImage.project_id == project_id)
        job_q = job_q.filter(AnalysisJob.project_id == project_id)
    if sample_id:
        img_q = img_q.filter(MicroscopicImage.sample_id == sample_id)
        job_q = job_q.filter(AnalysisJob.sample_id == sample_id)
    if status_filter:
        job_q = job_q.filter(AnalysisJob.status == status_filter)
    if date_from:
        try:
            dt = datetime.fromisoformat(date_from)
            job_q = job_q.filter(AnalysisJob.created_at >= dt)
        except ValueError:
            pass
    if date_to:
        try:
            dt = datetime.fromisoformat(date_to)
            job_q = job_q.filter(AnalysisJob.created_at <= dt)
        except ValueError:
            pass

    total_projects = proj_q.count()
    total_samples = samp_q.count()
    total_images = img_q.count()
    total_users = user_q.count()

    completed_live = job_q.filter(AnalysisJob.status == "completed").count()
    pending_live = job_q.filter(AnalysisJob.status.in_(["pending", "processing"])).count()
    failed_live = job_q.filter(AnalysisJob.status.in_(["failed", "model_not_configured"])).count()

    # Live particle counts
    det_res_q = db.query(DetectionResult).join(AnalysisJob).filter(
        DetectionResult.is_deleted == False, AnalysisJob.is_deleted == False  # noqa: E712
    )
    if lab_filter is not None:
        det_res_q = det_res_q.filter(AnalysisJob.laboratory_id == lab_filter)
    if project_id:
        det_res_q = det_res_q.filter(AnalysisJob.project_id == project_id)
    if sample_id:
        det_res_q = det_res_q.filter(AnalysisJob.sample_id == sample_id)

    live_det_results = det_res_q.all()
    live_particles = sum(d.total_particles for d in live_det_results)

    # Demo metrics strictly separated
    demo_results = db.query(DemoResult).filter(DemoResult.is_deleted == False).all()  # noqa: E712
    demo_datasets_count = db.query(func.count(DemoDataset.id)).filter(DemoDataset.is_deleted == False).scalar() or 0  # noqa: E712
    demo_particles = sum(r.total_particles for r in demo_results)

    # Category distribution based on requested mode
    category_counts: Dict[str, int] = {c: 0 for c in PARTICLE_CLASSES}
    confidence_bins = {"0.50–0.69": 0, "0.70–0.84": 0, "0.85–0.94": 0, "0.95–1.00": 0}
    sample_comparison = []
    project_comparison = defaultdict(lambda: {c: 0 for c in PARTICLE_CLASSES})
    trends_map = defaultdict(lambda: {"analyses": 0, "particles": 0})
    area_distribution = {"< 500 px": 0, "500–1500 px": 0, "1500–3500 px": 0, "> 3500 px": 0}

    def _bucket_conf(conf: float):
        if conf >= 0.95:
            confidence_bins["0.95–1.00"] += 1
        elif conf >= 0.85:
            confidence_bins["0.85–0.94"] += 1
        elif conf >= 0.70:
            confidence_bins["0.70–0.84"] += 1
        else:
            confidence_bins["0.50–0.69"] += 1

    def _bucket_area(area: float):
        if area < 500:
            area_distribution["< 500 px"] += 1
        elif area < 1500:
            area_distribution["500–1500 px"] += 1
        elif area < 3500:
            area_distribution["1500–3500 px"] += 1
        else:
            area_distribution["> 3500 px"] += 1

    if mode in ("live", "all"):
        for d in live_det_results:
            for cname, cnt in (d.class_counts_json or {}).items():
                if cname in category_counts and (not category or category == cname):
                    category_counts[cname] += int(cnt)
            day = d.created_at.strftime("%Y-%m-%d") if d.created_at else "unknown"
            trends_map[day]["analyses"] += 1
            trends_map[day]["particles"] += d.total_particles
            proj_title = d.job.project.title[:22] if (d.job and d.job.project) else "Unassigned"
            for cname, cnt in (d.class_counts_json or {}).items():
                if cname in project_comparison[proj_title]:
                    project_comparison[proj_title][cname] += int(cnt)
            for p in d.particles:
                if category and p.class_name != category:
                    continue
                _bucket_conf(p.confidence)
                _bucket_area(p.mask_area_px or p.bbox_area_px)

    if mode in ("demo", "all"):
        for r in demo_results:
            ds = r.demo_dataset
            for cname, cnt in (r.class_counts_json or {}).items():
                if cname in category_counts and (not category or category == cname):
                    category_counts[cname] += int(cnt)
            day = r.created_at.strftime("%Y-%m-%d") if r.created_at else "unknown"
            trends_map[day]["analyses"] += 1
            trends_map[day]["particles"] += r.total_particles
            label = f"[DEMO] {ds.sample_code}" if ds else "[DEMO]"
            entry = {"sample": label, **{c: int((r.class_counts_json or {}).get(c, 0)) for c in PARTICLE_CLASSES}}
            sample_comparison.append(entry)
            proj_label = f"DEMO: {ds.category_focus}" if ds else "DEMO"
            for cname, cnt in (r.class_counts_json or {}).items():
                if cname in project_comparison[proj_label]:
                    project_comparison[proj_label][cname] += int(cnt)
            for b in (r.boxes_json or []):
                if category and b.get("class_name") != category:
                    continue
                _bucket_conf(float(b.get("confidence", 0.0)))
                _bucket_area(float(b.get("mask_area_px") or b.get("bbox_area_px") or 0))

    # Genuine segmentation evaluation accuracy (strictly null when not evaluated!)
    seg_evals = (
        db.query(AnalysisMetric)
        .filter(
            AnalysisMetric.metric_scope == "segmentation",
            AnalysisMetric.evaluation_status == "EVALUATED",
        )
        .all()
    )
    avg_miou = round(sum(m.miou for m in seg_evals if m.miou is not None) / len(seg_evals), 4) if seg_evals else None
    avg_dice = round(sum(m.dice_score for m in seg_evals if m.dice_score is not None) / len(seg_evals), 4) if seg_evals else None

    distribution_series = [
        {"category": c, "count": category_counts[c], "color": CLASS_COLORS_HEX[c]}
        for c in PARTICLE_CLASSES
    ]
    total_cat = sum(category_counts.values())
    for item in distribution_series:
        item["percentage"] = round((item["count"] / total_cat) * 100.0, 1) if total_cat > 0 else 0.0

    return {
        "mode": mode,
        "data_label": "DEMO DATA" if mode == "demo" else ("LIVE + DEMO" if mode == "all" else "LIVE AI ANALYSIS"),
        "kpis": {
            "total_projects": total_projects,
            "total_samples": total_samples,
            "total_images": total_images,
            "total_detected_particles": demo_particles if mode == "demo" else (live_particles + demo_particles if mode == "all" else live_particles),
            "completed_analyses": len(demo_results) if mode == "demo" else (completed_live + len(demo_results) if mode == "all" else completed_live),
            "pending_analyses": 0 if mode == "demo" else pending_live,
            "failed_analyses": 0 if mode == "demo" else failed_live,
            "total_users": total_users,
            "demo_datasets_available": demo_datasets_count,
            "live_particles": live_particles,
            "demo_particles": demo_particles,
        },
        "charts": {
            "category_distribution": distribution_series,
            "trends": [
                {"date": k, "analyses": v["analyses"], "particles": v["particles"]}
                for k, v in sorted(trends_map.items())
            ],
            "project_comparison": [
                {"project": k, **v} for k, v in project_comparison.items()
            ],
            "sample_comparison": sample_comparison[:10],
            "confidence_distribution": [
                {"range": k, "count": v} for k, v in confidence_bins.items()
            ],
            "area_distribution": [
                {"range": k, "count": v} for k, v in area_distribution.items()
            ],
            "segmentation_accuracy": {
                "evaluation_status": "EVALUATED" if seg_evals else "NOT_EVALUATED",
                "miou": avg_miou,
                "dice_score": avg_dice,
                "evaluated_count": len(seg_evals),
            },
        },
    }


@router.get("/distribution")
def get_distribution(
    mode: str = Query("live", pattern="^(live|demo|all)$"),
    current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
):
    data = get_dashboard_stats(mode=mode, current_user=current_user, db=db)
    return {
        "mode": mode,
        "data_label": data["data_label"],
        "distribution": data["charts"]["category_distribution"],
        "area_distribution": data["charts"]["area_distribution"],
    }


@router.get("/trends")
def get_trends(
    mode: str = Query("live", pattern="^(live|demo|all)$"),
    current_user: User = Depends(require_permission("analytics:read")),
    db: Session = Depends(get_db),
):
    data = get_dashboard_stats(mode=mode, current_user=current_user, db=db)
    return {
        "mode": mode,
        "data_label": data["data_label"],
        "trends": data["charts"]["trends"],
    }
