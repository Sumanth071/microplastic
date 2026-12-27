"""Combined object detection + semantic segmentation particle association & morphometrics."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np

from app.core.constants import CLASS_NAME_TO_ID
from app.ml.detection.yolo_detector import DetectedBox, draw_bounding_boxes
from app.ml.segmentation.segmenter import colorize_label_mask, create_overlay


def associate_detections_with_mask(
    boxes: List[DetectedBox],
    label_mask: Optional[np.ndarray],
    scale_um_per_px: Optional[float] = None,
) -> List[Dict]:
    """Associate each detected bounding box with overlapping segmentation mask pixels.

    Strictly computes physical area (um^2) and equivalent diameter (um) ONLY
    when scale_um_per_px > 0 is explicitly calibrated on the image.
    """
    enriched: List[Dict] = []
    has_calibration = scale_um_per_px is not None and scale_um_per_px > 0
    px_area_um2 = (scale_um_per_px ** 2) if has_calibration else None

    for b in boxes:
        mask_area_px: Optional[float] = None
        overlap_ratio: Optional[float] = None

        if label_mask is not None:
            h, w = label_mask.shape[:2]
            x1 = max(0, min(w - 1, int(round(b.x1))))
            y1 = max(0, min(h - 1, int(round(b.y1))))
            x2 = max(x1 + 1, min(w, int(round(b.x2))))
            y2 = max(y1 + 1, min(h, int(round(b.y2))))
            roi = label_mask[y1:y2, x1:x2]
            target_cid = CLASS_NAME_TO_ID.get(b.class_name, b.class_id)
            matching_px = int(np.sum(roi == target_cid))
            fg_px = int(np.sum(roi > 0))
            box_px = max(1, (x2 - x1) * (y2 - y1))
            mask_area_px = float(matching_px if matching_px > 0 else fg_px)
            overlap_ratio = round(matching_px / box_px, 4)

        ref_area_px = mask_area_px if (mask_area_px is not None and mask_area_px > 0) else b.bbox_area_px
        physical_area_um2: Optional[float] = None
        eq_diameter_um: Optional[float] = None
        if has_calibration and px_area_um2 is not None:
            physical_area_um2 = round(ref_area_px * px_area_um2, 2)
            eq_diameter_um = round(math.sqrt(4.0 * physical_area_um2 / math.pi), 2)

        enriched.append(
            {
                "particle_index": b.particle_index,
                "class_id": b.class_id,
                "class_name": b.class_name,
                "confidence": b.confidence,
                "x1": b.x1,
                "y1": b.y1,
                "x2": b.x2,
                "y2": b.y2,
                "bbox_area_px": b.bbox_area_px,
                "mask_area_px": mask_area_px,
                "physical_area_um2": physical_area_um2,
                "equivalent_diameter_um": eq_diameter_um,
                "segmentation_iou_overlap": overlap_ratio,
            }
        )
    return enriched


def render_combined_overlay(
    image_path: str,
    label_mask: np.ndarray,
    boxes: List[DetectedBox],
    output_path: str,
    alpha: float = 0.44,
    banner: Optional[str] = None,
) -> Tuple[str, Optional[str]]:
    image_bgr = cv2.imread(str(image_path))
    if image_bgr is None:
        return "", "Unable to load source image for combined overlay"
    color_mask_rgb = colorize_label_mask(label_mask)
    overlay = create_overlay(image_bgr, color_mask_rgb, alpha=alpha)
    combined = draw_bounding_boxes(overlay, boxes, show_banner=banner)
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), combined)
    return str(out), None
