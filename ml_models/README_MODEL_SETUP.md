# Live AI Model Setup Guide

Both Live AI adapters are pre-configured in the database (`model_configurations`) and backend:

| Task | Architecture | Expected Weight Path | Status Requirement |
| :--- | :--- | :--- | :--- |
| Object Detection | Ultralytics YOLO (5-class: Sphere, Fragment, Fibre, Film, Foam) | `ml_models/detection/best.pt` | `ultralytics` + trained `.pt` file |
| Semantic Segmentation | MNv4-Conv-M-FPN (P2 + Boundary-Aware) | `ml_models/segmentation/mnv4_conv_m_fpn_best.pth` | `torch` + `torchvision` + trained `.pth` file |

## Windows Application Control Note

If you see:
`ImportError: DLL load failed while importing _C: An Application Control policy has blocked this file.`

That means Windows **Smart App Control / WDAC** on this PC is blocking PyTorch's native compiled DLL inside `.venv`. Options:
1. Run the backend using **Docker Desktop** (`docker compose up --build`, Linux container with no Windows DLL block — uncomment `requirements-ml.txt` in `backend/Dockerfile`).
2. Run inside **WSL2 (Ubuntu)** or on a Linux server / workstation.
3. Have your system administrator allow-list the Python environment if applicable.

## Training Real Microplastic Weights

### 1. Train YOLO Detection (`best.pt`)
Prepare `datasets/yolo/images/{train,val}` and `datasets/yolo/labels/{train,val}` (using `datasets/microplastics_yolo.yaml`), then run:
```bash
python backend/app/ml/detection/train_yolo.py --epochs 100 --imgsz 640
```

### 2. Train MNv4-Conv-M-FPN Segmentation (`mnv4_conv_m_fpn_best.pth`)
Prepare paired `datasets/training/{images,masks}` and `datasets/validation/{images,masks}` (single-channel PNG masks with class values `0=Background, 1=Sphere, 2=Fragment, 3=Fibre, 4=Film, 5=Foam`), then run:
```bash
python backend/app/ml/segmentation/train_mnv4_fpn.py --epochs 50 --batch-size 4
```

### 3. Activate in the Web App
Once both files exist in `ml_models/detection/best.pt` and `ml_models/segmentation/mnv4_conv_m_fpn_best.pth` (or custom paths set in **Settings → AI Model Configurations**), refresh the page and Live Mode will switch automatically from `MODEL NOT CONFIGURED` to **`READY`**.
