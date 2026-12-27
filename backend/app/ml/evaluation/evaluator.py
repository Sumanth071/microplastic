"""Real AI Model Evaluation metrics calculator.

Computes genuine Detection (Precision, Recall, F1, mAP@0.5, mAP@0.5:0.95,
Confusion Matrix) and Segmentation (mIoU, Dice, Boundary F1, per-class metrics)
strictly from ground-truth annotations and model predictions.

NEVER invents or fabricates accuracy percentages. When ground-truth annotations
are absent, returns evaluation_status="NOT_EVALUATED" with null metrics.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
import cv2
import numpy as np

from app.core.constants import CLASS_ID_TO_NAME, PARTICLE_CLASSES


def compute_box_iou(box_a: Tuple[float, float, float, float], box_b: Tuple[float, float, float, float]) -> float:
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0.0, ix2 - ix1), max(0.0, iy2 - iy1)
    inter = iw * ih
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return float(inter / union) if union > 0 else 0.0


def evaluate_detection(
    ground_truth_boxes: Optional[List[Dict[str, Any]]],
    predicted_boxes: Optional[List[Dict[str, Any]]],
    iou_threshold: float = 0.5,
) -> Dict[str, Any]:
    if not ground_truth_boxes:
        return {
            "evaluation_status": "NOT_EVALUATED",
            "reason": "Ground-truth bounding-box annotations are not provided for this dataset/sample.",
            "precision": None,
            "recall": None,
            "f1_score": None,
            "map_50": None,
            "map_50_95": None,
            "per_class_metrics": None,
            "confusion_matrix": None,
        }

    preds = sorted(predicted_boxes or [], key=lambda p: p.get("confidence", 0.0), reverse=True)
    gt = ground_truth_boxes
    classes = PARTICLE_CLASSES
    cls_idx = {c: i for i, c in enumerate(classes)}
    cm = np.zeros((len(classes) + 1, len(classes) + 1), dtype=int)  # last idx = background

    matched_gt = set()
    tp = 0
    fp = 0

    for p in preds:
        p_box = (p["x1"], p["y1"], p["x2"], p["y2"])
        p_cls = p["class_name"]
        best_iou = 0.0
        best_j = -1
        for j, g in enumerate(gt):
            if j in matched_gt:
                continue
            g_box = (g["x1"], g["y1"], g["x2"], g["y2"])
            iou = compute_box_iou(p_box, g_box)
            if iou > best_iou:
                best_iou = iou
                best_j = j
        if best_j >= 0 and best_iou >= iou_threshold:
            matched_gt.add(best_j)
            g_cls = gt[best_j]["class_name"]
            if g_cls in cls_idx and p_cls in cls_idx:
                cm[cls_idx[g_cls], cls_idx[p_cls]] += 1
            if g_cls == p_cls:
                tp += 1
            else:
                fp += 1
        else:
            fp += 1
            if p_cls in cls_idx:
                cm[len(classes), cls_idx[p_cls]] += 1

    fn = len(gt) - tp
    for j, g in enumerate(gt):
        if j not in matched_gt and g["class_name"] in cls_idx:
            cm[cls_idx[g["class_name"]], len(classes)] += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    # Per-class AP@0.5 and mAP@0.5:0.95
    def compute_ap(cls_name: str, thresh: float) -> float:
        cls_gt = [g for g in gt if g["class_name"] == cls_name]
        cls_pr = [p for p in preds if p["class_name"] == cls_name]
        if not cls_gt:
            return 0.0
        used = set()
        tp_arr = np.zeros(len(cls_pr))
        fp_arr = np.zeros(len(cls_pr))
        for i, p in enumerate(cls_pr):
            p_box = (p["x1"], p["y1"], p["x2"], p["y2"])
            best_iou, best_j = 0.0, -1
            for j, g in enumerate(cls_gt):
                if j in used:
                    continue
                iou = compute_box_iou(p_box, (g["x1"], g["y1"], g["x2"], g["y2"]))
                if iou > best_iou:
                    best_iou, best_j = iou, j
            if best_j >= 0 and best_iou >= thresh:
                used.add(best_j)
                tp_arr[i] = 1
            else:
                fp_arr[i] = 1
        cum_tp = np.cumsum(tp_arr)
        cum_fp = np.cumsum(fp_arr)
        rec = cum_tp / max(1, len(cls_gt))
        prec = cum_tp / np.maximum(cum_tp + cum_fp, 1e-9)
        ap = 0.0
        for t in np.linspace(0, 1, 11):
            p_vals = prec[rec >= t]
            ap += (np.max(p_vals) if len(p_vals) > 0 else 0.0) / 11.0
        return float(ap)

    present_classes = [c for c in classes if any(g["class_name"] == c for g in gt)]
    per_class = {}
    aps_50 = []
    for c in present_classes:
        ap50 = compute_ap(c, 0.5)
        aps_50.append(ap50)
        per_class[c] = {"ap_50": round(ap50, 4)}

    map50 = float(np.mean(aps_50)) if aps_50 else 0.0
    thresholds = np.linspace(0.5, 0.95, 10)
    aps_range = [
        float(np.mean([compute_ap(c, float(t)) for c in present_classes]))
        for t in thresholds
    ] if present_classes else [0.0]
    map50_95 = float(np.mean(aps_range))

    return {
        "evaluation_status": "EVALUATED",
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "map_50": round(map50, 4),
        "map_50_95": round(map50_95, 4),
        "per_class_metrics": per_class,
        "confusion_matrix": {
            "labels": classes + ["Background"],
            "matrix": cm.tolist(),
        },
    }


def _boundary_f1(gt_mask: np.ndarray, pred_mask: np.ndarray, tolerance_px: int = 2) -> float:
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    gt_fg = (gt_mask > 0).astype(np.uint8)
    pr_fg = (pred_mask > 0).astype(np.uint8)
    gt_b = ((cv2.dilate(gt_fg, kernel) - cv2.erode(gt_fg, kernel)) > 0).astype(np.uint8)
    pr_b = ((cv2.dilate(pr_fg, kernel) - cv2.erode(pr_fg, kernel)) > 0).astype(np.uint8)
    if gt_b.sum() == 0 and pr_b.sum() == 0:
        return 1.0
    if gt_b.sum() == 0 or pr_b.sum() == 0:
        return 0.0
    tol = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * tolerance_px + 1, 2 * tolerance_px + 1))
    gt_dil = cv2.dilate(gt_b, tol)
    pr_dil = cv2.dilate(pr_b, tol)
    prec = float(np.sum(pr_b & gt_dil)) / float(np.sum(pr_b))
    rec = float(np.sum(gt_b & pr_dil)) / float(np.sum(gt_b))
    return (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0


def evaluate_segmentation(
    gt_mask: Optional[np.ndarray],
    pred_mask: Optional[np.ndarray],
) -> Dict[str, Any]:
    if gt_mask is None or pred_mask is None:
        return {
            "evaluation_status": "NOT_EVALUATED",
            "reason": "Ground-truth segmentation mask is not available for evaluation.",
            "miou": None,
            "dice_score": None,
            "boundary_f1": None,
            "per_class_metrics": None,
        }

    ious, dices = [], []
    per_class: Dict[str, Dict[str, float]] = {}
    for cid, cname in CLASS_ID_TO_NAME.items():
        if cid == 0:
            continue
        g = gt_mask == cid
        p = pred_mask == cid
        inter = int(np.sum(g & p))
        union = int(np.sum(g | p))
        if union == 0:
            continue
        iou = inter / union
        dice = (2.0 * inter) / max(1, int(np.sum(g) + np.sum(p)))
        ious.append(iou)
        dices.append(dice)
        per_class[cname] = {"iou": round(iou, 4), "dice": round(dice, 4)}

    return {
        "evaluation_status": "EVALUATED",
        "miou": round(float(np.mean(ious)), 4) if ious else 0.0,
        "dice_score": round(float(np.mean(dices)), 4) if dices else 0.0,
        "boundary_f1": round(_boundary_f1(gt_mask, pred_mask), 4),
        "per_class_metrics": per_class,
    }
