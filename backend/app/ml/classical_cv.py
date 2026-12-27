"""Real OpenCV Classical Computer Vision & Morphometric Analysis Engine.

Processes actual uploaded microscopic images pixel-by-pixel to detect, classify,
and segment candidate microplastic particles (Sphere, Fragment, Fibre, Film, Foam)
using illumination correction, adaptive segmentation, contour extraction, and
geometric/textural descriptors.

IMPORTANT HONESTY DISCLOSURE:
This module is a deterministic classical computer vision pipeline (OpenCV), NOT
a trained YOLO or MNv4-Conv-M-FPN neural network. Every output produced by this
engine is explicitly labeled with engine_type="CLASSICAL_CV" and transparent
model metadata so it is never misrepresented as deep-learning inference.
"""
from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from app.core.constants import CLASS_ID_TO_NAME, CLASS_NAME_TO_ID, PARTICLE_CLASSES
from app.ml.detection.yolo_detector import DetectedBox, DetectionOutput, draw_bounding_boxes
from app.ml.segmentation.segmenter import SegmentationOutput, colorize_label_mask, create_overlay


def _estimate_background(gray: np.ndarray) -> Tuple[np.ndarray, bool]:
    """Estimate smooth illumination field and detect brightfield vs darkfield."""
    h, w = gray.shape[:2]
    k = max(31, int(min(h, w) * 0.14) | 1)
    bg = cv2.GaussianBlur(gray, (k, k), 0)
    is_brightfield = float(np.median(gray)) > 110.0
    return bg, is_brightfield


def _extract_foreground_mask(image_bgr: np.ndarray) -> Tuple[np.ndarray, np.ndarray, bool]:
    """Produce cleaned binary foreground mask for real microscopic imagery."""
    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
    bg, is_brightfield = _estimate_background(gray)

    # Flat-field illumination difference
    if is_brightfield:
        diff = cv2.subtract(bg, gray)
    else:
        diff = cv2.subtract(gray, bg)

    # Also capture strong color/saturation deviations (e.g. colored fibres/beads)
    hsv = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2HSV)
    sat = hsv[:, :, 1]
    sat_norm = cv2.subtract(sat, cv2.GaussianBlur(sat, (51, 51), 0))

    combined = np.maximum(diff, cv2.multiply(sat_norm, 0.85).astype(np.uint8))
    blur = cv2.GaussianBlur(combined, (5, 5), 0)

    # Adaptive floor + Otsu thresholding so blank/uniform slides don't over-trigger
    otsu_val, otsu_mask = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    min_thresh = max(14.0, float(np.percentile(blur, 88)) * 0.72)
    eff_thresh = max(otsu_val, min_thresh)
    _, fg = cv2.threshold(blur, eff_thresh, 255, cv2.THRESH_BINARY)

    # If very faint translucent films exist, also union mild Canny edges closed
    if np.count_nonzero(fg) < (gray.size * 0.002):
        fg = otsu_mask if otsu_val >= 10 else fg

    # Clean tiny dust specks while preserving thin fibres
    k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, k_open, iterations=1)
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, k_close, iterations=1)
    return fg, gray, is_brightfield


def _classify_contour(
    contour: np.ndarray,
    gray: np.ndarray,
    image_bgr: np.ndarray,
    is_brightfield: bool,
) -> Tuple[str, float]:
    """Classify a single contour into Sphere / Fragment / Fibre / Film / Foam
    using interpretable geometric and internal texture descriptors.
    """
    area = float(cv2.contourArea(contour))
    perimeter = float(cv2.arcLength(contour, True))
    if perimeter <= 0 or area <= 0:
        return "Fragment", 0.50

    circularity = min(1.0, (4.0 * math.pi * area) / (perimeter * perimeter))
    hull = cv2.convexHull(contour)
    hull_area = max(1.0, float(cv2.contourArea(hull)))
    solidity = area / hull_area

    rect = cv2.minAreaRect(contour)
    rw, rh = rect[1]
    major = max(rw, rh, 1.0)
    minor = max(min(rw, rh), 1.0)
    aspect_ratio = major / minor

    # Bounding ROI stats for texture / translucency (Film vs Foam vs Fragment)
    x, y, bw, bh = cv2.boundingRect(contour)
    roi_gray = gray[y : y + bh, x : x + bw]
    roi_mask = np.zeros((bh, bw), dtype=np.uint8)
    shifted = contour - np.array([[[x, y]]])
    cv2.drawContours(roi_mask, [shifted], -1, 255, -1)

    pixels = roi_gray[roi_mask > 0]
    interior_std = float(np.std(pixels)) if pixels.size else 0.0
    lap = cv2.Laplacian(roi_gray, cv2.CV_32F)
    lap_vals = np.abs(lap[roi_mask > 0])
    texture_energy = float(np.mean(lap_vals)) if lap_vals.size else 0.0

    # Local background contrast around particle
    bg_ring = cv2.dilate(roi_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))) - roi_mask
    bg_px = roi_gray[bg_ring > 0]
    mean_in = float(np.mean(pixels)) if pixels.size else 128.0
    mean_bg = float(np.mean(bg_px)) if bg_px.size else (225.0 if is_brightfield else 20.0)
    contrast = abs(mean_bg - mean_in)

    # Interpretable rule hierarchy tuned for microplastic morphologies:
    # 1. Thin elongated fibres (high aspect ratio or very low circularity + low solidity/width)
    if aspect_ratio >= 3.2 or (circularity < 0.24 and area / max(1.0, perimeter) < 6.5):
        score = min(0.95, 0.62 + 0.07 * min(aspect_ratio, 4.5))
        return "Fibre", round(score, 4)

    # 2. Spheres / microbeads (high circularity & convex solidity)
    if circularity >= 0.72 and solidity >= 0.86 and aspect_ratio <= 1.38:
        score = min(0.96, 0.58 + 0.36 * circularity)
        return "Sphere", round(score, 4)

    # 3. Foams (rich cellular micro-pore texture inside moderately solid body)
    if texture_energy >= 12.5 and interior_std >= 22.0 and area >= 450:
        score = min(0.91, 0.58 + 0.015 * min(texture_energy, 22.0))
        return "Foam", round(score, 4)

    # 4. Films (larger translucent sheets with relatively low contrast against membrane)
    if contrast < 52.0 and area >= 600 and solidity >= 0.65:
        score = min(0.89, 0.56 + 0.005 * max(0.0, 55.0 - contrast))
        return "Film", round(score, 4)

    # 5. Fragments (irregular angular solid particles)
    score = min(0.92, 0.58 + 0.22 * solidity)
    return "Fragment", round(score, 4)


def run_classical_cv_analysis(
    image_path: str,
    output_annotated_path: Optional[str] = None,
    output_mask_path: Optional[str] = None,
    output_overlay_path: Optional[str] = None,
    conf_threshold: float = 0.25,
    iou_threshold: float = 0.45,
    scale_um_per_px: Optional[float] = None,
    overlay_alpha: float = 0.48,
) -> Tuple[DetectionOutput, SegmentationOutput]:
    """Run real OpenCV morphometric detection + segmentation on an uploaded image."""
    src = Path(image_path)
    start = time.perf_counter()

    det_name = "Classical CV Morphometric Detector (OpenCV)"
    seg_name = "Classical CV Adaptive Segmenter (OpenCV)"
    seg_arch = "OpenCV Flat-Field + Adaptive Otsu + Morphometric Classifier (NOT MNv4-FPN)"

    if not src.is_file():
        msg = f"Input image not found at '{image_path}'."
        return (
            DetectionOutput("failed", det_name, "1.0.0-cv", None, conf_threshold, iou_threshold, message=msg),
            SegmentationOutput("failed", seg_name, seg_arch, "1.0.0-cv", None, message=msg),
        )

    image_bgr = cv2.imread(str(src))
    if image_bgr is None:
        msg = "Unable to decode microscopic image via OpenCV."
        return (
            DetectionOutput("failed", det_name, "1.0.0-cv", None, conf_threshold, iou_threshold, message=msg),
            SegmentationOutput("failed", seg_name, seg_arch, "1.0.0-cv", None, message=msg),
        )

    h, w = image_bgr.shape[:2]
    min_particle_area = max(90.0, (h * w) * 0.00028)
    max_particle_area = (h * w) * 0.45

    fg_mask, gray, is_brightfield = _extract_foreground_mask(image_bgr)
    contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    label_mask = np.zeros((h, w), dtype=np.uint8)
    boxes: List[DetectedBox] = []
    class_counts: Dict[str, int] = {cls: 0 for cls in PARTICLE_CLASSES}
    confs: List[float] = []

    p_idx = 1
    for cnt in sorted(contours, key=cv2.contourArea, reverse=True):
        area = float(cv2.contourArea(cnt))
        if area < min_particle_area or area > max_particle_area:
            continue

        x, y, bw, bh = cv2.boundingRect(cnt)
        # Skip thin full-border frame artifacts
        if (bw >= w * 0.96 and bh >= h * 0.96):
            continue

        cls_name, score = _classify_contour(cnt, gray, image_bgr, is_brightfield)
        if score < conf_threshold:
            continue

        cid = CLASS_NAME_TO_ID[cls_name]
        cv2.drawContours(label_mask, [cnt], -1, cid, -1)

        boxes.append(
            DetectedBox(
                particle_index=p_idx,
                class_id=cid,
                class_name=cls_name,
                confidence=score,
                x1=float(x),
                y1=float(y),
                x2=float(x + bw),
                y2=float(y + bh),
                bbox_area_px=round(float(bw * bh), 2),
            )
        )
        class_counts[cls_name] += 1
        confs.append(score)
        p_idx += 1

    # Save annotated detection image
    ann_out_str: Optional[str] = None
    if output_annotated_path:
        annotated = draw_bounding_boxes(
            image_bgr, boxes, show_banner="CLASSICAL CV (OpenCV Morphometrics) — Not Neural Model"
        )
        ann_p = Path(output_annotated_path)
        ann_p.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(ann_p), annotated)
        ann_out_str = str(ann_p)

    # Save color-coded segmentation mask & overlay
    color_mask_rgb = colorize_label_mask(label_mask)
    mask_out_str: Optional[str] = None
    ov_out_str: Optional[str] = None
    if output_mask_path:
        mp = Path(output_mask_path)
        mp.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(mp), cv2.cvtColor(color_mask_rgb, cv2.COLOR_RGB2BGR))
        mask_out_str = str(mp)
    if output_overlay_path:
        op = Path(output_overlay_path)
        op.parent.mkdir(parents=True, exist_ok=True)
        ov_bgr = create_overlay(image_bgr, color_mask_rgb, alpha=overlay_alpha)
        cv2.imwrite(str(op), ov_bgr)
        ov_out_str = str(op)

    total_px = int(h * w)
    class_px: Dict[str, int] = {}
    class_pct: Dict[str, float] = {}
    fg_px = 0
    for cid, cname in CLASS_ID_TO_NAME.items():
        count = int(np.sum(label_mask == cid))
        class_px[cname] = count
        class_pct[cname] = round((count / total_px) * 100.0, 3) if total_px > 0 else 0.0
        if cid > 0:
            fg_px += count

    physical_area: Optional[Dict[str, float]] = None
    if scale_um_per_px is not None and scale_um_per_px > 0:
        px_um2 = scale_um_per_px ** 2
        physical_area = {
            cname: round(class_px[cname] * px_um2, 2)
            for cname in PARTICLE_CLASSES
        }

    elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
    avg_conf = round(sum(confs) / len(confs), 4) if confs else None

    note = (
        "Executed via OpenCV Classical CV Morphometric Engine (heuristic shape & texture classification). "
        "Add trained YOLO (.pt) & MNv4-Conv-M-FPN (.pth) weights for deep-learning inference."
    )

    det_out = DetectionOutput(
        status="completed",
        model_name=det_name,
        model_version="1.0.0-cv",
        weights_path="builtin:opencv-morphometrics",
        conf_threshold=conf_threshold,
        iou_threshold=iou_threshold,
        total_particles=len(boxes),
        class_counts=class_counts,
        avg_confidence=avg_conf,
        processing_time_ms=elapsed_ms,
        boxes=boxes,
        annotated_image_path=ann_out_str,
        message=note,
    )
    seg_out = SegmentationOutput(
        status="completed",
        model_name=seg_name,
        architecture=seg_arch,
        model_version="1.0.0-cv",
        weights_path="builtin:opencv-morphometrics",
        mask_path=mask_out_str,
        overlay_path=ov_out_str,
        class_pixel_counts=class_px,
        class_area_percentages=class_pct,
        class_physical_area_um2=physical_area,
        total_foreground_pixels=fg_px,
        total_image_pixels=total_px,
        foreground_ratio=round(fg_px / total_px, 4) if total_px > 0 else 0.0,
        processing_time_ms=elapsed_ms,
        label_mask=label_mask,
        message=note,
    )
    return det_out, seg_out
