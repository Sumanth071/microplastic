"""Quick Demo Mode dataset generator and manager.

Generates 12 realistic synthetic microscopic images with precomputed bounding boxes,
color-coded semantic segmentation masks, overlays, and morphometric measurements.

STRICT SEPARATION: All demo records live in demo_datasets / demo_results and are
unmistakably labeled 'DEMO DATA'. They are never mixed with live AI predictions.
"""
from __future__ import annotations

import math
import random
import shutil
import uuid
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.constants import CLASS_COLORS_RGB, CLASS_ID_TO_NAME, CLASS_NAME_TO_ID, PARTICLE_CLASSES
from app.ml.detection.yolo_detector import DetectedBox, draw_bounding_boxes
from app.ml.segmentation.segmenter import colorize_label_mask, create_overlay
from app.models.auth import User
from app.models.system import DemoDataset, DemoResult

# 12 curated academic presentation scenarios covering all 5 morphologies + mixed samples
DEMO_SPECS: List[Dict] = [
    {
        "sample_code": "DEMO-SPH-001",
        "title": "Coastal Microbeads (Spheres Dominant)",
        "category_focus": "Sphere",
        "magnification": "40x",
        "scale_um_per_px": 1.25,
        "description": "Synthetic microscopy field illustrating spherical polystyrene microbeads commonly recovered from coastal surface water.",
        "particles": {"Sphere": 8, "Fragment": 1, "Fibre": 0, "Film": 0, "Foam": 0},
        "seed": 101,
    },
    {
        "sample_code": "DEMO-FRG-002",
        "title": "Estuary Sediment Fragments",
        "category_focus": "Fragment",
        "magnification": "20x",
        "scale_um_per_px": 2.5,
        "description": "Irregular angular polyethylene and polypropylene secondary fragments from synthetic sediment filtration.",
        "particles": {"Sphere": 0, "Fragment": 7, "Fibre": 1, "Film": 0, "Foam": 0},
        "seed": 102,
    },
    {
        "sample_code": "DEMO-FIB-003",
        "title": "Wastewater Effluent Fibres",
        "category_focus": "Fibre",
        "magnification": "40x",
        "scale_um_per_px": 1.1,
        "description": "Thin elongated synthetic textile fibres testing high-resolution P2 feature extraction and boundary fidelity.",
        "particles": {"Sphere": 0, "Fragment": 0, "Fibre": 7, "Film": 0, "Foam": 0},
        "seed": 103,
    },
    {
        "sample_code": "DEMO-FLM-004",
        "title": "Packaging Film Residues",
        "category_focus": "Film",
        "magnification": "20x",
        "scale_um_per_px": 2.2,
        "description": "Translucent sheet-like low-density polymer films presenting low contrast against membrane filters.",
        "particles": {"Sphere": 1, "Fragment": 0, "Fibre": 0, "Film": 5, "Foam": 0},
        "seed": 104,
    },
    {
        "sample_code": "DEMO-FOM-005",
        "title": "Expanded Polystyrene Foams",
        "category_focus": "Foam",
        "magnification": "10x",
        "scale_um_per_px": 4.0,
        "description": "Porous cellular foam particles exhibiting internal micro-bubble texture under brightfield illumination.",
        "particles": {"Sphere": 0, "Fragment": 1, "Fibre": 0, "Film": 0, "Foam": 6},
        "seed": 105,
    },
    {
        "sample_code": "DEMO-MIX-006",
        "title": "Mixed Harbour Surface Water",
        "category_focus": "Mixed",
        "magnification": "40x",
        "scale_um_per_px": 1.25,
        "description": "Heterogeneous sample combining spheres, angular fragments, and thin synthetic fibres.",
        "particles": {"Sphere": 3, "Fragment": 3, "Fibre": 3, "Film": 1, "Foam": 0},
        "seed": 106,
    },
    {
        "sample_code": "DEMO-MIX-007",
        "title": "Mixed River Delta Sample",
        "category_focus": "Mixed",
        "magnification": "20x",
        "scale_um_per_px": 2.0,
        "description": "Balanced five-class demonstration image containing every microplastic morphological category.",
        "particles": {"Sphere": 2, "Fragment": 2, "Fibre": 2, "Film": 2, "Foam": 2},
        "seed": 107,
    },
    {
        "sample_code": "DEMO-MIX-008",
        "title": "Dense Urban Runoff Filter",
        "category_focus": "Mixed",
        "magnification": "40x",
        "scale_um_per_px": 1.5,
        "description": "Higher particle count scenario illustrating overlapping bounding boxes and multi-scale segmentation.",
        "particles": {"Sphere": 4, "Fragment": 4, "Fibre": 3, "Film": 1, "Foam": 1},
        "seed": 108,
    },
    {
        "sample_code": "DEMO-FIB-009",
        "title": "Laundry Effluent Fine Fibres",
        "category_focus": "Fibre",
        "magnification": "100x",
        "scale_um_per_px": 0.48,
        "description": "High-magnification curved fibres highlighting boundary-aware edge refinement.",
        "particles": {"Sphere": 1, "Fragment": 0, "Fibre": 6, "Film": 1, "Foam": 0},
        "seed": 109,
    },
    {
        "sample_code": "DEMO-FRG-010",
        "title": "Weathered Beach Sand Fragments & Foams",
        "category_focus": "Fragment",
        "magnification": "10x",
        "scale_um_per_px": 3.8,
        "description": "Macro-fragmented debris paired with weathered expanded foam granules.",
        "particles": {"Sphere": 0, "Fragment": 5, "Fibre": 0, "Film": 1, "Foam": 4},
        "seed": 110,
    },
    {
        "sample_code": "DEMO-SPH-011",
        "title": "Industrial Cosmetic Microspheres",
        "category_focus": "Sphere",
        "magnification": "40x",
        "scale_um_per_px": 1.0,
        "description": "Uniformly calibrated microbead field useful for demonstrating area and equivalent diameter computation.",
        "particles": {"Sphere": 10, "Fragment": 0, "Fibre": 1, "Film": 0, "Foam": 0},
        "seed": 111,
    },
    {
        "sample_code": "DEMO-FLM-012",
        "title": "Agricultural Soil Films & Fibres",
        "category_focus": "Film",
        "magnification": "20x",
        "scale_um_per_px": 2.1,
        "description": "Mulch-film remnants alongside degraded synthetic fibres extracted from agricultural runoff.",
        "particles": {"Sphere": 0, "Fragment": 2, "Fibre": 3, "Film": 4, "Foam": 0},
        "seed": 112,
    },
]


def _make_microscope_background(w: int, h: int, rng: random.Random, np_rng: np.random.Generator) -> np.ndarray:
    """Create realistic brightfield microscopy membrane filter background."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w / 2.0 + rng.uniform(-30, 30), h / 2.0 + rng.uniform(-25, 25)
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / max(w, h)
    base_val = 232.0 - 38.0 * (dist ** 1.6)
    tint = np.array([rng.uniform(-4, 6), rng.uniform(-2, 4), rng.uniform(-6, 2)], dtype=np.float32)

    img = np.zeros((h, w, 3), dtype=np.float32)
    for c in range(3):
        img[:, :, c] = base_val + tint[c]

    # Subtle filter grid lines (typical gridded nitrocellulose membrane)
    step = rng.choice([80, 96, 120])
    for gx in range(step, w, step):
        img[:, gx : gx + 1, :] -= 9
    for gy in range(step, h, step):
        img[gy : gy + 1, :, :] -= 9

    # Sensor/substrate grain
    noise = np_rng.normal(0, 3.2, (h, w, 3)).astype(np.float32)
    img = np.clip(img + noise, 0, 255).astype(np.uint8)
    return img


def _render_particle(
    canvas: np.ndarray,
    label_mask: np.ndarray,
    cls_name: str,
    rng: random.Random,
    occupied: List[Tuple[int, int, int, int]],
) -> Optional[Tuple[int, int, int, int]]:
    h, w = canvas.shape[:2]
    cid = CLASS_NAME_TO_ID[cls_name]
    temp_mask = np.zeros((h, w), dtype=np.uint8)

    for _attempt in range(25):
        cx = rng.randint(55, w - 55)
        cy = rng.randint(55, h - 55)

        if cls_name == "Sphere":
            r = rng.randint(12, 28)
            box = (cx - r, cy - r, cx + r, cy + r)
            if any(not (box[2] < ox1 or box[0] > ox2 or box[3] < oy1 or box[1] > oy2) for ox1, oy1, ox2, oy2 in occupied):
                continue
            cv2.circle(temp_mask, (cx, cy), r, 255, -1)
            # Soft spherical shaded appearance in microscopy
            color = (rng.randint(60, 120), rng.randint(70, 130), rng.randint(155, 225))
            cv2.circle(canvas, (cx, cy), r, color, -1, cv2.LINE_AA)
            cv2.circle(canvas, (cx, cy), r, (35, 35, 55), 2, cv2.LINE_AA)
            # Specular highlight
            hx, hy = cx - int(r * 0.35), cy - int(r * 0.35)
            cv2.circle(canvas, (hx, hy), max(3, int(r * 0.25)), (240, 244, 255), -1, cv2.LINE_AA)
            break

        elif cls_name == "Fragment":
            n_pts = rng.randint(5, 8)
            base_r = rng.randint(18, 38)
            pts = []
            for k in range(n_pts):
                ang = (2 * math.pi * k) / n_pts + rng.uniform(-0.28, 0.28)
                rad = base_r * rng.uniform(0.55, 1.25)
                pts.append([int(cx + rad * math.cos(ang)), int(cy + rad * math.sin(ang))])
            arr = np.array(pts, dtype=np.int32)
            x, y, bw, bh = cv2.boundingRect(arr)
            if x < 10 or y < 32 or x + bw > w - 10 or y + bh > h - 10:
                continue
            box = (x, y, x + bw, y + bh)
            if any(not (box[2] < ox1 or box[0] > ox2 or box[3] < oy1 or box[1] > oy2) for ox1, oy1, ox2, oy2 in occupied):
                continue
            cv2.fillPoly(temp_mask, [arr], 255)
            color = (rng.randint(120, 200), rng.randint(60, 125), rng.randint(30, 85))
            cv2.fillPoly(canvas, [arr], color, cv2.LINE_AA)
            cv2.polylines(canvas, [arr], True, (25, 35, 60), 2, cv2.LINE_AA)
            # Internal fracture line
            cv2.line(canvas, tuple(pts[0]), tuple(pts[n_pts // 2]), (220, 228, 240), 1, cv2.LINE_AA)
            break

        elif cls_name == "Fibre":
            pts = [[cx, cy]]
            ang = rng.uniform(0, 2 * math.pi)
            segs = rng.randint(5, 8)
            seg_len = rng.randint(14, 24)
            px, py = float(cx), float(cy)
            valid = True
            for _ in range(segs):
                ang += rng.uniform(-0.65, 0.65)
                px += seg_len * math.cos(ang)
                py += seg_len * math.sin(ang)
                if px < 14 or px > w - 14 or py < 36 or py > h - 14:
                    valid = False
                    break
                pts.append([int(px), int(py)])
            if not valid:
                continue
            arr = np.array(pts, dtype=np.int32)
            x, y, bw, bh = cv2.boundingRect(arr)
            box = (max(0, x - 5), max(0, y - 5), min(w, x + bw + 5), min(h, y + bh + 5))
            thickness = rng.randint(3, 5)
            cv2.polylines(temp_mask, [arr], False, 255, thickness + 2)
            color = (rng.randint(25, 70), rng.randint(115, 165), rng.randint(155, 220))
            cv2.polylines(canvas, [arr], False, (35, 45, 55), thickness + 2, cv2.LINE_AA)
            cv2.polylines(canvas, [arr], False, color, thickness, cv2.LINE_AA)
            break

        elif cls_name == "Film":
            n_pts = rng.randint(6, 9)
            rx = rng.randint(28, 48)
            ry = rng.randint(18, 34)
            pts = []
            for k in range(n_pts):
                ang = (2 * math.pi * k) / n_pts + rng.uniform(-0.2, 0.2)
                pts.append([int(cx + rx * rng.uniform(0.75, 1.15) * math.cos(ang)), int(cy + ry * rng.uniform(0.75, 1.15) * math.sin(ang))])
            arr = np.array(pts, dtype=np.int32)
            x, y, bw, bh = cv2.boundingRect(arr)
            if x < 10 or y < 32 or x + bw > w - 10 or y + bh > h - 10:
                continue
            box = (x, y, x + bw, y + bh)
            if any(not (box[2] < ox1 or box[0] > ox2 or box[3] < oy1 or box[1] > oy2) for ox1, oy1, ox2, oy2 in occupied):
                continue
            cv2.fillPoly(temp_mask, [arr], 255)
            overlay_film = canvas.copy()
            color = (rng.randint(95, 145), rng.randint(175, 220), rng.randint(100, 150))
            cv2.fillPoly(overlay_film, [arr], color, cv2.LINE_AA)
            cv2.addWeighted(overlay_film, 0.42, canvas, 0.58, 0, canvas)
            cv2.polylines(canvas, [arr], True, (50, 110, 65), 1, cv2.LINE_AA)
            # Crease line
            cv2.line(canvas, tuple(pts[1]), tuple(pts[-2]), (220, 240, 220), 1, cv2.LINE_AA)
            break

        elif cls_name == "Foam":
            rx = rng.randint(24, 40)
            ry = rng.randint(20, 34)
            box = (cx - rx, cy - ry, cx + rx, cy + ry)
            if box[0] < 10 or box[1] < 32 or box[2] > w - 10 or box[3] > h - 10:
                continue
            if any(not (box[2] < ox1 or box[0] > ox2 or box[3] < oy1 or box[1] > oy2) for ox1, oy1, ox2, oy2 in occupied):
                continue
            cv2.ellipse(temp_mask, (cx, cy), (rx, ry), rng.uniform(0, 180), 0, 360, 255, -1)
            ys, xs = np.where(temp_mask > 0)
            if len(xs) == 0:
                continue
            canvas[temp_mask > 0] = (rng.randint(190, 220), rng.randint(165, 200), rng.randint(200, 232))
            # Cellular pores inside foam
            for _ in range(rng.randint(8, 16)):
                px = cx + rng.randint(-rx + 8, rx - 8)
                py = cy + rng.randint(-ry + 8, ry - 8)
                pr = rng.randint(3, 7)
                if temp_mask[min(h - 1, max(0, py)), min(w - 1, max(0, px))] > 0:
                    cv2.circle(canvas, (px, py), pr, (125, 95, 145), 1, cv2.LINE_AA)
                    cv2.circle(canvas, (px, py), max(1, pr - 1), (236, 228, 242), -1, cv2.LINE_AA)
            contours, _ = cv2.findContours(temp_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            cv2.drawContours(canvas, contours, -1, (90, 50, 115), 2, cv2.LINE_AA)
            x, y, bw, bh = cv2.boundingRect(contours[0])
            box = (x, y, x + bw, y + bh)
            break
    else:
        return None

    label_mask[temp_mask > 0] = cid
    occupied.append(box)
    return box


def _generate_single_demo_asset(spec: Dict, out_dir: Path) -> Dict:
    w, h = 640, 480
    rng = random.Random(spec["seed"])
    np_rng = np.random.default_rng(spec["seed"])

    canvas = _make_microscope_background(w, h, rng, np_rng)
    label_mask = np.zeros((h, w), dtype=np.uint8)
    occupied: List[Tuple[int, int, int, int]] = []
    boxes: List[DetectedBox] = []
    precomputed_boxes: List[Dict] = []
    class_counts: Dict[str, int] = {cls: 0 for cls in PARTICLE_CLASSES}
    scale = spec.get("scale_um_per_px", 1.25)

    p_idx = 1
    for cls_name, count in spec["particles"].items():
        for _ in range(count):
            box = _render_particle(canvas, label_mask, cls_name, rng, occupied)
            if box is None:
                continue
            x1, y1, x2, y2 = box
            conf = round(rng.uniform(0.84, 0.98), 4)
            bbox_area = float((x2 - x1) * (y2 - y1))
            cid = CLASS_NAME_TO_ID[cls_name]
            roi = label_mask[y1:y2, x1:x2]
            mask_area_px = float(np.sum(roi == cid))
            phys_area = round(mask_area_px * (scale ** 2), 2) if scale else None
            eq_diam = round(math.sqrt(4.0 * phys_area / math.pi), 2) if phys_area else None

            det_box = DetectedBox(
                particle_index=p_idx,
                class_id=cid,
                class_name=cls_name,
                confidence=conf,
                x1=float(x1),
                y1=float(y1),
                x2=float(x2),
                y2=float(y2),
                bbox_area_px=bbox_area,
            )
            boxes.append(det_box)
            precomputed_boxes.append(
                {
                    "particle_index": p_idx,
                    "class_id": cid,
                    "class_name": cls_name,
                    "confidence": conf,
                    "x1": float(x1),
                    "y1": float(y1),
                    "x2": float(x2),
                    "y2": float(y2),
                    "bbox_area_px": round(bbox_area, 2),
                    "mask_area_px": round(mask_area_px, 2),
                    "physical_area_um2": phys_area,
                    "equivalent_diameter_um": eq_diam,
                    "segmentation_iou_overlap": round(mask_area_px / max(1.0, bbox_area), 4),
                }
            )
            class_counts[cls_name] += 1
            p_idx += 1

    # Add scale bar on original microscopic image (bottom right)
    bar_px = 80
    bar_um = int(round(bar_px * scale))
    cv2.rectangle(canvas, (w - bar_px - 22, h - 30), (w - 14, h - 10), (255, 255, 255), -1)
    cv2.rectangle(canvas, (w - bar_px - 18, h - 19), (w - 18, h - 15), (15, 23, 42), -1)
    cv2.putText(
        canvas,
        f"{bar_um} um",
        (w - bar_px - 16, h - 22),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.38,
        (15, 23, 42),
        1,
        cv2.LINE_AA,
    )

    color_mask_rgb = colorize_label_mask(label_mask)
    det_img = draw_bounding_boxes(canvas, boxes, show_banner="DEMO DATA — PRECOMPUTED DETECTION")
    overlay_img = create_overlay(canvas, color_mask_rgb, alpha=0.48)
    combined_img = draw_bounding_boxes(overlay_img, boxes, show_banner="DEMO DATA — PRECOMPUTED COMBINED OUTPUT")

    code = spec["sample_code"]
    orig_path = out_dir / f"{code}_original.png"
    det_path = out_dir / f"{code}_detection.png"
    mask_path = out_dir / f"{code}_mask.png"
    ov_path = out_dir / f"{code}_overlay.png"
    comb_path = out_dir / f"{code}_combined.png"

    cv2.imwrite(str(orig_path), canvas)
    cv2.imwrite(str(det_path), det_img)
    cv2.imwrite(str(mask_path), cv2.cvtColor(color_mask_rgb, cv2.COLOR_RGB2BGR))
    cv2.imwrite(str(ov_path), overlay_img)
    cv2.imwrite(str(comb_path), combined_img)

    pixel_counts = {
        cname: int(np.sum(label_mask == cid))
        for cid, cname in CLASS_ID_TO_NAME.items()
    }
    area_um2 = {
        cname: round(pixel_counts[cname] * (scale ** 2), 2)
        for cname in PARTICLE_CLASSES
    }

    return {
        "sample_code": code,
        "title": spec["title"],
        "description": spec["description"],
        "category_focus": spec["category_focus"],
        "source_label": "DEMO DATA",
        "magnification": spec["magnification"],
        "scale_um_per_px": scale,
        "original_image_path": str(orig_path),
        "detection_image_path": str(det_path),
        "mask_image_path": str(mask_path),
        "overlay_image_path": str(ov_path),
        "combined_overlay_path": str(comb_path),
        "width_px": w,
        "height_px": h,
        "precomputed_boxes_json": precomputed_boxes,
        "precomputed_class_counts_json": class_counts,
        "precomputed_pixel_counts_json": pixel_counts,
        "precomputed_area_um2_json": area_um2,
        "is_active": True,
    }


def seed_demo_datasets(db: Session, force_reset: bool = False) -> int:
    demo_dir = settings.datasets_path / "demo"
    if force_reset:
        # Soft-reset existing demo records & results
        db.query(DemoResult).delete()
        db.query(DemoDataset).delete()
        db.commit()
        if demo_dir.exists():
            shutil.rmtree(demo_dir, ignore_errors=True)

    demo_dir.mkdir(parents=True, exist_ok=True)
    existing_codes = {
        row[0] for row in db.query(DemoDataset.sample_code).all()
    }
    created = 0
    for spec in DEMO_SPECS:
        if spec["sample_code"] in existing_codes and not force_reset:
            # Ensure asset files exist
            if (demo_dir / f"{spec['sample_code']}_original.png").is_file():
                continue
        payload = _generate_single_demo_asset(spec, demo_dir)
        existing = db.query(DemoDataset).filter(DemoDataset.sample_code == spec["sample_code"]).first()
        if existing:
            for k, v in payload.items():
                setattr(existing, k, v)
        else:
            db.add(DemoDataset(**payload))
            created += 1
    db.commit()
    return created


def execute_demo_analysis(
    db: Session,
    demo_dataset: DemoDataset,
    user: User,
    notes: Optional[str] = None,
) -> DemoResult:
    boxes = demo_dataset.precomputed_boxes_json or []
    confs = [b.get("confidence", 0.0) for b in boxes if isinstance(b, dict)]
    avg_conf = round(sum(confs) / len(confs), 4) if confs else None

    result = DemoResult(
        result_code=f"DR-{uuid.uuid4().hex[:8].upper()}",
        demo_dataset_id=demo_dataset.id,
        executed_by_id=user.id,
        data_label="DEMO DATA",
        status="completed",
        total_particles=len(boxes),
        class_counts_json=demo_dataset.precomputed_class_counts_json or {},
        pixel_counts_json=demo_dataset.precomputed_pixel_counts_json or {},
        area_um2_json=demo_dataset.precomputed_area_um2_json,
        boxes_json=boxes,
        avg_confidence=avg_conf,
        processing_time_ms=round(14.0 + len(boxes) * 1.4, 2),
        notes=notes or "Precomputed demonstration output (DEMO DATA — not a live model inference).",
    )
    db.add(result)
    db.commit()
    db.refresh(result)
    return result
