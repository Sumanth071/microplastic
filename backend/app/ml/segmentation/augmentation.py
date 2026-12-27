"""Class-aware data augmentation pipeline for microplastic training.

Prioritizes geometric and photometric transformations that preserve thin
fibres and translucent films while boosting underrepresented morphologies.
"""
from __future__ import annotations

import random
from typing import Dict, Tuple
import cv2
import numpy as np


def class_aware_augment(
    image: np.ndarray,
    mask: np.ndarray,
    rare_class_ids: Tuple[int, ...] = (3, 4, 5),  # Fibre, Film, Foam
    rng: random.Random | None = None,
) -> Tuple[np.ndarray, np.ndarray, Dict[str, bool]]:
    r = rng or random
    img = image.copy()
    msk = mask.copy()
    applied: Dict[str, bool] = {}

    contains_rare = any(np.any(msk == cid) for cid in rare_class_ids)
    aug_prob = 0.85 if contains_rare else 0.50

    if r.random() < aug_prob:
        # Random horizontal/vertical flip
        if r.random() < 0.5:
            img = cv2.flip(img, 1)
            msk = cv2.flip(msk, 1)
            applied["hflip"] = True
        if r.random() < 0.5:
            img = cv2.flip(img, 0)
            msk = cv2.flip(msk, 0)
            applied["vflip"] = True

    if r.random() < aug_prob:
        # 90-degree rotations preserve thin fibre pixels without interpolation blur
        k = r.choice([1, 2, 3])
        img = np.rot90(img, k).copy()
        msk = np.rot90(msk, k).copy()
        applied["rot90"] = True

    if r.random() < (0.65 if contains_rare else 0.35):
        # Mild brightness/contrast jitter simulating microscope illumination drift
        alpha = r.uniform(0.85, 1.15)
        beta = r.uniform(-14, 14)
        img = np.clip(img.astype(np.float32) * alpha + beta, 0, 255).astype(np.uint8)
        applied["photometric"] = True

    return img, msk, applied


def extract_boundary_target(mask: np.ndarray, kernel_size: int = 3) -> np.ndarray:
    """Derive binary morphological boundary map from a semantic label mask."""
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kernel_size, kernel_size))
    fg = (mask > 0).astype(np.uint8)
    dilated = cv2.dilate(fg, kernel, iterations=1)
    eroded = cv2.erode(fg, kernel, iterations=1)
    boundary = ((dilated - eroded) > 0).astype(np.uint8)
    return boundary
