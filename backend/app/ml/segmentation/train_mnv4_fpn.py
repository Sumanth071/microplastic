"""Training script for MNv4-Conv-M-FPN (P2 + Boundary-Aware) Microplastic Segmentation.

Expected dataset structure:
    datasets/training/
        images/   (*.png, *.jpg, *.jpeg)
        masks/    (*.png single-channel label masks with pixel values 0..5)
                  0=Background, 1=Sphere, 2=Fragment, 3=Fibre, 4=Film, 5=Foam
    datasets/validation/
        images/
        masks/

Usage (from project root):
    .venv\\Scripts\\python.exe backend/app/ml/segmentation/train_mnv4_fpn.py --epochs 50 --batch-size 4

Saves best checkpoint (by validation mIoU) to:
    ml_models/segmentation/mnv4_conv_m_fpn_best.pth
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import cv2
import numpy as np

BACKEND_DIR = Path(__file__).resolve().parents[3]
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ml.segmentation.augmentation import class_aware_augment, extract_boundary_target
from app.ml.segmentation.mnv4_fpn import BoundaryAwareMicroplasticLoss, build_mnv4_conv_m_fpn


def main():
    parser = argparse.ArgumentParser(description="Train MNv4-Conv-M-FPN + P2 + Boundary-Aware segmenter")
    parser.add_argument("--train-dir", default=str(PROJECT_ROOT / "datasets" / "training"))
    parser.add_argument("--val-dir", default=str(PROJECT_ROOT / "datasets" / "validation"))
    parser.add_argument("--output", default=str(PROJECT_ROOT / "ml_models" / "segmentation" / "mnv4_conv_m_fpn_best.pth"))
    parser.add_argument("--img-size", type=int, default=512)
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--lr", type=float, default=1e-3)
    args = parser.parse_args()

    import torch
    from torch.utils.data import DataLoader, Dataset

    class MicroplasticSegDataset(Dataset):
        def __init__(self, root: Path, img_size: int, augment: bool):
            self.img_dir = root / "images"
            self.mask_dir = root / "masks"
            self.img_size = img_size
            self.augment = augment
            self.samples = []
            if self.img_dir.is_dir() and self.mask_dir.is_dir():
                for img_p in sorted(self.img_dir.glob("*")):
                    if img_p.suffix.lower() not in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
                        continue
                    mask_p = self.mask_dir / f"{img_p.stem}.png"
                    if mask_p.is_file():
                        self.samples.append((img_p, mask_p))

        def __len__(self):
            return len(self.samples)

        def __getitem__(self, idx):
            img_p, mask_p = self.samples[idx]
            img = cv2.cvtColor(cv2.imread(str(img_p)), cv2.COLOR_BGR2RGB)
            mask = cv2.imread(str(mask_p), cv2.IMREAD_GRAYSCALE)
            img = cv2.resize(img, (self.img_size, self.img_size), interpolation=cv2.INTER_LINEAR)
            mask = cv2.resize(mask, (self.img_size, self.img_size), interpolation=cv2.INTER_NEAREST)
            mask = np.clip(mask, 0, 5).astype(np.int64)

            if self.augment:
                img, mask, _ = class_aware_augment(img, mask)

            boundary = extract_boundary_target(mask)
            img_t = torch.from_numpy(img).float().permute(2, 0, 1) / 255.0
            mean = torch.tensor([0.485, 0.456, 0.406]).view(3, 1, 1)
            std = torch.tensor([0.229, 0.224, 0.225]).view(3, 1, 1)
            img_t = (img_t - mean) / std
            return img_t, torch.from_numpy(mask).long(), torch.from_numpy(boundary).float()

    train_ds = MicroplasticSegDataset(Path(args.train_dir), args.img_size, augment=True)
    val_ds = MicroplasticSegDataset(Path(args.val_dir), args.img_size, augment=False)
    if len(train_ds) == 0:
        raise SystemExit(
            f"No paired training images/masks found in {args.train_dir}. "
            "Place matching files in images/ and masks/ (0..5 class indices)."
        )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Training MNv4-Conv-M-FPN (P2 + Boundary-Aware) on {device} | train={len(train_ds)} val={len(val_ds)}")

    model = build_mnv4_conv_m_fpn(num_classes=6).to(device)
    criterion = BoundaryAwareMicroplasticLoss(num_classes=6)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)

    train_loader = DataLoader(train_ds, batch_size=args.batch_size, shuffle=True, drop_last=False)
    val_loader = DataLoader(val_ds, batch_size=args.batch_size, shuffle=False) if len(val_ds) > 0 else None

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    best_miou = -1.0

    for epoch in range(1, args.epochs + 1):
        model.train()
        train_loss = 0.0
        for imgs, masks, bounds in train_loader:
            imgs, masks, bounds = imgs.to(device), masks.to(device), bounds.to(device)
            optimizer.zero_grad()
            seg_logits, bound_logits = model(imgs)
            loss = criterion(seg_logits, bound_logits, masks, bounds)
            loss.backward()
            optimizer.step()
            train_loss += loss.item()
        scheduler.step()
        train_loss /= max(1, len(train_loader))

        if val_loader:
            model.eval()
            ious = []
            with torch.no_grad():
                for imgs, masks, _ in val_loader:
                    imgs, masks = imgs.to(device), masks.to(device)
                    preds = torch.argmax(model(imgs)[0], dim=1)
                    for cid in range(1, 6):
                        g = masks == cid
                        p = preds == cid
                        union = (g | p).sum().item()
                        if union > 0:
                            ious.append((g & p).sum().item() / union)
            miou = float(np.mean(ious)) if ious else 0.0
            print(f"Epoch {epoch:03d}/{args.epochs} | loss={train_loss:.4f} | val_mIoU={miou:.4f}")
            if miou > best_miou:
                best_miou = miou
                torch.save({"model_state_dict": model.state_dict(), "val_miou": miou, "epoch": epoch}, out_path)
        else:
            print(f"Epoch {epoch:03d}/{args.epochs} | loss={train_loss:.4f}")
            torch.save({"model_state_dict": model.state_dict(), "epoch": epoch}, out_path)

    print(f"Saved checkpoint to {out_path}")


if __name__ == "__main__":
    main()
