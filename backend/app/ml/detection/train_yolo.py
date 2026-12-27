"""Training script for 5-class YOLO Microplastic Object Detector.

Dataset structure expected (YOLO format):
    datasets/yolo/
        images/train/  (*.jpg, *.png)
        images/val/    (*.jpg, *.png)
        labels/train/  (*.txt — class_id cx cy w h normalized)
        labels/val/    (*.txt)

Class IDs:
    0: Sphere | 1: Fragment | 2: Fibre | 3: Film | 4: Foam

Usage (from project root, in an environment where PyTorch runs):
    .venv\\Scripts\\python.exe backend/app/ml/detection/train_yolo.py --epochs 100 --imgsz 640

Saves best trained weights to:
    ml_models/detection/best.pt
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[4]


def main():
    parser = argparse.ArgumentParser(description="Train 5-class YOLO microplastic detector")
    parser.add_argument("--data", default=str(PROJECT_ROOT / "datasets" / "microplastics_yolo.yaml"))
    parser.add_argument("--base-model", default="yolov8m.pt")
    parser.add_argument("--epochs", type=int, default=100)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--output", default=str(PROJECT_ROOT / "ml_models" / "detection" / "best.pt"))
    args = parser.parse_args()

    from ultralytics import YOLO

    model = YOLO(args.base_model)
    results = model.train(
        data=args.data,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        project=str(PROJECT_ROOT / "ml_models" / "detection" / "runs"),
        name="microplastic_yolo",
    )

    best_pt = Path(results.save_dir) / "weights" / "best.pt"
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if best_pt.is_file():
        shutil.copy2(best_pt, out_path)
        print(f"Copied best trained YOLO weights to {out_path}")
    else:
        print(f"Training completed. Inspect weights inside {results.save_dir}")


if __name__ == "__main__":
    main()
