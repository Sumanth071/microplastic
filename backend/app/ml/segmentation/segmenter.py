"""Semantic segmentation inference adapter for MNv4-Conv-M-FPN (P2 + Boundary-Aware).

Strictly loads real trained PyTorch weights for the MNv4-Conv-M-FPN architecture.
Never substitutes an unrelated model or fabricates masks.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional

import cv2
import numpy as np

from app.core.constants import CLASS_COLORS_RGB, CLASS_ID_TO_NAME, PARTICLE_CLASSES
from app.ml.segmentation.mnv4_fpn import build_mnv4_conv_m_fpn


@dataclass
class SegmentationOutput:
    status: str  # "completed" | "model_not_configured" | "failed"
    model_name: str
    architecture: str
    model_version: str
    weights_path: Optional[str]
    mask_path: Optional[str] = None
    overlay_path: Optional[str] = None
    class_pixel_counts: Dict[str, int] = field(default_factory=dict)
    class_area_percentages: Dict[str, float] = field(default_factory=dict)
    class_physical_area_um2: Optional[Dict[str, float]] = None
    total_foreground_pixels: int = 0
    total_image_pixels: int = 0
    foreground_ratio: float = 0.0
    processing_time_ms: float = 0.0
    label_mask: Optional[np.ndarray] = None
    message: Optional[str] = None


def colorize_label_mask(label_mask: np.ndarray) -> np.ndarray:
    """Convert HxW class index mask (0..5) to RGB color-coded image."""
    h, w = label_mask.shape[:2]
    color_rgb = np.zeros((h, w, 3), dtype=np.uint8)
    for class_id, class_name in CLASS_ID_TO_NAME.items():
        rgb = CLASS_COLORS_RGB[class_name]
        color_rgb[label_mask == class_id] = rgb
    return color_rgb


def create_overlay(
    image_bgr: np.ndarray,
    color_mask_rgb: np.ndarray,
    alpha: float = 0.48,
) -> np.ndarray:
    """Blend original BGR image with RGB color-coded segmentation mask."""
    color_mask_bgr = cv2.cvtColor(color_mask_rgb, cv2.COLOR_RGB2BGR)
    fg = np.any(color_mask_rgb > 0, axis=2)
    overlay = image_bgr.copy()
    blended = cv2.addWeighted(image_bgr, 1.0 - alpha, color_mask_bgr, alpha, 0)
    overlay[fg] = blended[fg]
    return overlay


_CACHED_TORCH_STATUS: Dict[str, Any] = {"checked": False, "installed": False, "error": None}


def _check_torch_once() -> tuple[bool, Optional[str]]:
    if not _CACHED_TORCH_STATUS["checked"]:
        _CACHED_TORCH_STATUS["checked"] = True
        try:
            import torch  # noqa: F401
            _CACHED_TORCH_STATUS["installed"] = True
            _CACHED_TORCH_STATUS["error"] = None
        except ModuleNotFoundError:
            _CACHED_TORCH_STATUS["installed"] = False
            _CACHED_TORCH_STATUS["error"] = "PyTorch is not installed in the backend environment."
        except Exception as exc:
            _CACHED_TORCH_STATUS["installed"] = False
            _CACHED_TORCH_STATUS["error"] = f"PyTorch could not be loaded ({exc})."
    return _CACHED_TORCH_STATUS["installed"], _CACHED_TORCH_STATUS["error"]


class MNv4FPNSegmenter:
    """Adapter managing the MNv4-Conv-M-FPN (P2 + Boundary-Aware) model."""

    def __init__(
        self,
        weights_path: Optional[str] = None,
        model_name: str = "MNv4-Conv-M-FPN Microplastic Segmenter",
        model_version: str = "1.0.0",
        input_size: int = 512,
    ):
        self.weights_path = weights_path
        self.model_name = model_name
        self.architecture = "MNv4-Conv-M-FPN (P2 + Boundary-Aware)"
        self.model_version = model_version
        self.input_size = input_size
        self._model = None

    def check_availability(self) -> Dict[str, Any]:
        weights_exist = bool(
            self.weights_path and Path(self.weights_path).is_file()
        )
        torch_installed, torch_error = _check_torch_once()

        if not torch_installed:
            reason = torch_error
        elif not weights_exist:
            reason = f"Trained MNv4-Conv-M-FPN weights not found at '{self.weights_path}'."
        else:
            reason = None

        return {
            "configured": weights_exist and torch_installed,
            "architecture": self.architecture,
            "weights_path": self.weights_path,
            "weights_found": weights_exist,
            "torch_installed": torch_installed,
            "status": "READY"
            if (weights_exist and torch_installed)
            else "MODEL NOT CONFIGURED",
            "reason": reason,
        }

    def _load_model(self):
        import torch

        if self._model is None:
            model = build_mnv4_conv_m_fpn(num_classes=6)
            device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            checkpoint = torch.load(str(self.weights_path), map_location=device)
            state_dict = (
                checkpoint.get("model_state_dict", checkpoint.get("state_dict", checkpoint))
                if isinstance(checkpoint, dict)
                else checkpoint
            )
            model.load_state_dict(state_dict, strict=True)
            model.to(device)
            model.eval()
            self._model = (model, device)
        return self._model

    def predict(
        self,
        image_path: str,
        output_mask_path: str,
        output_overlay_path: str,
        scale_um_per_px: Optional[float] = None,
        overlay_alpha: float = 0.48,
    ) -> SegmentationOutput:
        avail = self.check_availability()
        if not avail["configured"]:
            return SegmentationOutput(
                status="model_not_configured",
                model_name=self.model_name,
                architecture=self.architecture,
                model_version=self.model_version,
                weights_path=self.weights_path,
                message=(
                    f"MODEL NOT CONFIGURED: {avail['reason']} "
                    "Place trained MNv4-Conv-M-FPN weights (.pth) in ml_models/segmentation/ "
                    "or switch to QUICK DEMO mode for presentation."
                ),
            )

        src = Path(image_path)
        if not src.is_file():
            return SegmentationOutput(
                status="failed",
                model_name=self.model_name,
                architecture=self.architecture,
                model_version=self.model_version,
                weights_path=self.weights_path,
                message=f"Input image not found at '{image_path}'.",
            )

        start = time.perf_counter()
        try:
            import torch

            image_bgr = cv2.imread(str(src))
            if image_bgr is None:
                raise ValueError("Unable to read image via OpenCV.")
            orig_h, orig_w = image_bgr.shape[:2]

            rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
            resized = cv2.resize(rgb, (self.input_size, self.input_size), interpolation=cv2.INTER_LINEAR)
            tensor = torch.from_numpy(resized).float().permute(2, 0, 1).unsqueeze(0) / 255.0

            model, device = self._load_model()
            mean = torch.tensor([0.485, 0.456, 0.406], device=device).view(1, 3, 1, 1)
            std = torch.tensor([0.229, 0.224, 0.225], device=device).view(1, 3, 1, 1)
            inp = (tensor.to(device) - mean) / std

            with torch.no_grad():
                seg_logits, _ = model(inp)
                pred_small = torch.argmax(seg_logits, dim=1).squeeze(0).cpu().numpy().astype(np.uint8)

            label_mask = cv2.resize(pred_small, (orig_w, orig_h), interpolation=cv2.INTER_NEAREST)
            color_mask_rgb = colorize_label_mask(label_mask)
            overlay_bgr = create_overlay(image_bgr, color_mask_rgb, alpha=overlay_alpha)

            mask_out = Path(output_mask_path)
            overlay_out = Path(output_overlay_path)
            mask_out.parent.mkdir(parents=True, exist_ok=True)
            overlay_out.parent.mkdir(parents=True, exist_ok=True)

            cv2.imwrite(str(mask_out), cv2.cvtColor(color_mask_rgb, cv2.COLOR_RGB2BGR))
            cv2.imwrite(str(overlay_out), overlay_bgr)

            total_px = int(orig_h * orig_w)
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
                px_area_um2 = scale_um_per_px ** 2
                physical_area = {
                    cname: round(class_px[cname] * px_area_um2, 2)
                    for cname in PARTICLE_CLASSES
                }

            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return SegmentationOutput(
                status="completed",
                model_name=self.model_name,
                architecture=self.architecture,
                model_version=self.model_version,
                weights_path=self.weights_path,
                mask_path=str(mask_out),
                overlay_path=str(overlay_out),
                class_pixel_counts=class_px,
                class_area_percentages=class_pct,
                class_physical_area_um2=physical_area,
                total_foreground_pixels=fg_px,
                total_image_pixels=total_px,
                foreground_ratio=round(fg_px / total_px, 4) if total_px > 0 else 0.0,
                processing_time_ms=round(elapsed_ms, 2),
                label_mask=label_mask,
            )
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return SegmentationOutput(
                status="failed",
                model_name=self.model_name,
                architecture=self.architecture,
                model_version=self.model_version,
                weights_path=self.weights_path,
                processing_time_ms=round(elapsed_ms, 2),
                message=f"Segmentation inference error: {exc}",
            )
