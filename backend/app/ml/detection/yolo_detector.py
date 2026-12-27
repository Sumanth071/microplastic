"""YOLO-based object detection adapter for microplastic particle localization.

Strictly executes real Ultralytics YOLO inference when trained weights are
configured and accessible. Never fabricates predictions or falls back to demo data.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
import numpy as np

from app.core.constants import CLASS_COLORS_RGB, CLASS_NAME_TO_ID, PARTICLE_CLASSES

# BGR equivalents for OpenCV rendering
CLASS_COLORS_BGR = {
    k: (v[2], v[1], v[0]) for k, v in CLASS_COLORS_RGB.items()
}


@dataclass
class DetectedBox:
    particle_index: int
    class_id: int
    class_name: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float
    bbox_area_px: float


@dataclass
class DetectionOutput:
    status: str  # "completed" | "model_not_configured" | "failed"
    model_name: str
    model_version: str
    weights_path: Optional[str]
    conf_threshold: float
    iou_threshold: float
    total_particles: int = 0
    class_counts: Dict[str, int] = field(default_factory=dict)
    avg_confidence: Optional[float] = None
    processing_time_ms: float = 0.0
    boxes: List[DetectedBox] = field(default_factory=list)
    annotated_image_path: Optional[str] = None
    message: Optional[str] = None


def _normalize_class_name(raw_name: str, class_id: int) -> str:
    lower = raw_name.strip().lower()
    mapping = {
        "sphere": "Sphere",
        "spheres": "Sphere",
        "bead": "Sphere",
        "pellet": "Sphere",
        "fragment": "Fragment",
        "fragments": "Fragment",
        "fibre": "Fibre",
        "fibres": "Fibre",
        "fiber": "Fibre",
        "fibers": "Fibre",
        "film": "Film",
        "films": "Film",
        "foam": "Foam",
        "foams": "Foam",
    }
    if lower in mapping:
        return mapping[lower]
    if 0 <= class_id < len(PARTICLE_CLASSES):
        return PARTICLE_CLASSES[class_id]
    return raw_name.title()


def draw_bounding_boxes(
    image_bgr: np.ndarray,
    boxes: List[DetectedBox],
    show_banner: Optional[str] = None,
) -> np.ndarray:
    canvas = image_bgr.copy()
    h, w = canvas.shape[:2]
    thickness = max(2, int(round(min(h, w) / 280)))
    font_scale = max(0.45, min(h, w) / 1100.0)

    for b in boxes:
        color = CLASS_COLORS_BGR.get(b.class_name, (20, 184, 166))
        p1 = (int(round(b.x1)), int(round(b.y1)))
        p2 = (int(round(b.x2)), int(round(b.y2)))
        cv2.rectangle(canvas, p1, p2, color, thickness)

        label = f"{b.class_name} {b.confidence:.2f}"
        (tw, th), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, 1
        )
        ly1 = max(0, p1[1] - th - baseline - 6)
        ly2 = ly1 + th + baseline + 6
        cv2.rectangle(canvas, (p1[0], ly1), (min(w - 1, p1[0] + tw + 8), ly2), color, -1)
        text_color = (0, 0, 0) if b.class_name == "Fibre" else (255, 255, 255)
        cv2.putText(
            canvas,
            label,
            (p1[0] + 4, ly2 - baseline - 3),
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            text_color,
            1,
            cv2.LINE_AA,
        )

    if show_banner:
        cv2.rectangle(canvas, (0, 0), (w, 28), (15, 23, 42), -1)
        cv2.putText(
            canvas,
            show_banner,
            (10, 19),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.52,
            (251, 191, 36),
            1,
            cv2.LINE_AA,
        )
    return canvas


class YOLOMicroplasticDetector:
    """Modular adapter around Ultralytics YOLO for 5-class microplastic detection."""

    def __init__(
        self,
        weights_path: Optional[str] = None,
        model_name: str = "YOLO Microplastic Detector",
        model_version: str = "1.0.0",
    ):
        self.weights_path = weights_path
        self.model_name = model_name
        self.model_version = model_version
        self._model = None

    def check_availability(self) -> Dict[str, Any]:
        weights_exist = bool(
            self.weights_path and Path(self.weights_path).is_file()
        )
        ultralytics_installed = False
        ultralytics_error: Optional[str] = None
        try:
            import ultralytics  # noqa: F401
            ultralytics_installed = True
        except ModuleNotFoundError:
            ultralytics_error = "Ultralytics package is not installed in the backend environment."
        except Exception as exc:
            ultralytics_error = f"Ultralytics could not be loaded ({exc})."

        if not ultralytics_installed:
            reason = ultralytics_error
        elif not weights_exist:
            reason = f"Trained YOLO weights file not found at '{self.weights_path}'."
        else:
            reason = None

        return {
            "configured": weights_exist and ultralytics_installed,
            "weights_path": self.weights_path,
            "weights_found": weights_exist,
            "ultralytics_installed": ultralytics_installed,
            "status": "READY"
            if (weights_exist and ultralytics_installed)
            else "MODEL NOT CONFIGURED",
            "reason": reason,
        }

    def _load_model(self):
        if self._model is None:
            from ultralytics import YOLO
            self._model = YOLO(str(self.weights_path))
        return self._model

    def predict(
        self,
        image_path: str,
        output_annotated_path: str,
        conf_threshold: float = 0.25,
        iou_threshold: float = 0.45,
        imgsz: int = 640,
    ) -> DetectionOutput:
        avail = self.check_availability()
        if not avail["configured"]:
            return DetectionOutput(
                status="model_not_configured",
                model_name=self.model_name,
                model_version=self.model_version,
                weights_path=self.weights_path,
                conf_threshold=conf_threshold,
                iou_threshold=iou_threshold,
                message=(
                    f"MODEL NOT CONFIGURED: {avail['reason']} "
                    "Place trained weights (.pt) in ml_models/detection/ or update Model Configurations, "
                    "or switch to QUICK DEMO mode for presentation."
                ),
            )

        src = Path(image_path)
        if not src.is_file():
            return DetectionOutput(
                status="failed",
                model_name=self.model_name,
                model_version=self.model_version,
                weights_path=self.weights_path,
                conf_threshold=conf_threshold,
                iou_threshold=iou_threshold,
                message=f"Input image not found at '{image_path}'.",
            )

        start = time.perf_counter()
        try:
            model = self._load_model()
            results = model.predict(
                source=str(src),
                conf=conf_threshold,
                iou=iou_threshold,
                imgsz=imgsz,
                verbose=False,
            )
            image_bgr = cv2.imread(str(src))
            if image_bgr is None:
                raise ValueError("Unable to decode microscopic image via OpenCV.")

            boxes: List[DetectedBox] = []
            class_counts: Dict[str, int] = {cls: 0 for cls in PARTICLE_CLASSES}
            confs: List[float] = []

            result = results[0]
            names = getattr(result, "names", {}) or {}
            if result.boxes is not None and len(result.boxes) > 0:
                xyxy = result.boxes.xyxy.cpu().numpy()
                cls_ids = result.boxes.cls.cpu().numpy().astype(int)
                scores = result.boxes.conf.cpu().numpy()

                for idx, (coords, cid, score) in enumerate(zip(xyxy, cls_ids, scores)):
                    x1, y1, x2, y2 = [float(c) for c in coords]
                    raw_name = str(names.get(int(cid), f"class_{cid}"))
                    cls_name = _normalize_class_name(raw_name, int(cid))
                    area_px = max(0.0, (x2 - x1) * (y2 - y1))
                    canonical_id = CLASS_NAME_TO_ID.get(cls_name, int(cid) + 1)
                    boxes.append(
                        DetectedBox(
                            particle_index=idx + 1,
                            class_id=canonical_id,
                            class_name=cls_name,
                            confidence=round(float(score), 4),
                            x1=round(x1, 2),
                            y1=round(y1, 2),
                            x2=round(x2, 2),
                            y2=round(y2, 2),
                            bbox_area_px=round(area_px, 2),
                        )
                    )
                    class_counts[cls_name] = class_counts.get(cls_name, 0) + 1
                    confs.append(float(score))

            annotated = draw_bounding_boxes(image_bgr, boxes)
            out_path = Path(output_annotated_path)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(out_path), annotated)

            elapsed_ms = (time.perf_counter() - start) * 1000.0
            avg_conf = round(sum(confs) / len(confs), 4) if confs else None

            return DetectionOutput(
                status="completed",
                model_name=self.model_name,
                model_version=self.model_version,
                weights_path=self.weights_path,
                conf_threshold=conf_threshold,
                iou_threshold=iou_threshold,
                total_particles=len(boxes),
                class_counts=class_counts,
                avg_confidence=avg_conf,
                processing_time_ms=round(elapsed_ms, 2),
                boxes=boxes,
                annotated_image_path=str(out_path),
            )
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return DetectionOutput(
                status="failed",
                model_name=self.model_name,
                model_version=self.model_version,
                weights_path=self.weights_path,
                conf_threshold=conf_threshold,
                iou_threshold=iou_threshold,
                processing_time_ms=round(elapsed_ms, 2),
                message=f"YOLO inference error: {exc}",
            )
