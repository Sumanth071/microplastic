# Enhanced Object Detection and Multi-Scale Boundary-Aware Semantic Segmentation Framework for Automated Microplastic Analysis in Microscopic Images

**Author:** Sumanth Kumar  
**Affiliation:** Department of Computer Science and Environmental Research — Final-Year Academic Research Project  
**Source Code:** https://github.com/Sumanth071/microplastic  
**LaTeX IEEEtran Source:** [ieee_microplastic_paper.tex](file:///c:/Users/Sumanth/Desktop/Projects/Microplastic/paper/ieee_microplastic_paper.tex)

---

## Abstract

Manual microscopic inspection of environmental microplastics is time-consuming, subjective, and prone to fatigue-induced misclassification, particularly for thin elongated fibres and translucent polymer films. This paper presents an end-to-end, database-driven software and computer vision framework that integrates YOLO-based object detection with a custom multi-scale, boundary-aware semantic segmentation network built upon MobileNetV4-Conv-M and a Feature Pyramid Network (*MNv4-Conv-M-FPN*). To preserve fine spatial detail on small spheres and narrow fibres, the segmentation decoder incorporates high-resolution P2 (stride 4) feature extraction, multi-scale fusion across P2–P5, an auxiliary boundary-attention edge supervision head, a composite Cross-Entropy + Multi-Class Dice + Boundary Binary Cross-Entropy loss, and class-aware geometric/photometric augmentation. The system classifies five canonical morphologies—**Spheres, Fragments, Fibres, Films, and Foams**—and associates bounding boxes with pixel-level masks to calculate calibrated morphometrics ($\mu\text{m}^2$ area and equivalent diameter) strictly when pixel-to-micrometer scale calibration is supplied. Beyond model architecture, the framework delivers a full-stack laboratory web platform featuring FastAPI, SQLAlchemy 2.0 with Alembic migrations, PostgreSQL-ready schema design (18 domain tables), five-role JWT-based RBAC, background job processing, interactive React/TypeScript analytics, ReportLab scientific PDF/CSV reports, a strictly segregated *Quick Demo* mode (12 synthetic samples), and an explicitly labeled deterministic OpenCV classical computer vision fallback engine. Empirical deep-learning metrics are honestly reported as **`NOT EVALUATED`** pending training on annotated ground-truth datasets.

**Index Terms—** Microplastics, Object Detection, YOLO, Semantic Segmentation, MobileNetV4, Feature Pyramid Network, Boundary-Aware Learning, Microscopy Analysis, Full-Stack Laboratory Platform.

---

## I. Introduction

Environmental microplastics ($< 5\,\text{mm}$) pose persistent ecological risks across marine, freshwater, wastewater, and sediment matrices [1]. Reliable monitoring requires quantitative classification across five morphological classes: **Spheres**, **Fragments**, **Fibres**, **Films**, and **Foams**. Manual brightfield microscopy suffers from high labor cost, operator bias, poor contrast on thin fibres and translucent films, and fragmented spreadsheet workflows.

This project delivers a unified, scientifically honest research framework featuring:
1. A modular **Ultralytics YOLO** 5-class object detection adapter with configurable confidence and IoU thresholds.
2. A native PyTorch **MNv4-Conv-M-FPN** semantic segmentation network with **P2 high-resolution fusion**, an auxiliary **boundary-attention edge head**, a composite **CE + Dice + Boundary BCE loss**, and **class-aware augmentation**.
3. A **combined particle association & calibration pipeline** converting pixels to $\mu\text{m}^2$ strictly when scale calibration is provided.
4. Explicit multi-mode separation across **Live Trained AI**, **Classical CV (OpenCV Morphometrics)**, and **Quick Demo (`DEMO DATA`)**.
5. A **full-stack laboratory platform** with 18 relational tables, 5-role RBAC, audit logging, background jobs, live analytics, and automated ReportLab PDF/CSV report generation.

---

## II. System Architecture

| Layer | Technologies & Responsibilities |
| :--- | :--- |
| Frontend UI | React 18, TypeScript, Vite, Tailwind CSS, Recharts, React Router v6, Axios, Lucide Icons |
| Backend API | Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, PyJWT, bcrypt, WebSockets |
| Database | PostgreSQL 16 (Docker/prod), Alembic migrations, SQLite fallback (local dev), 18 domain tables |
| Deep Learning | PyTorch, torchvision, Ultralytics YOLO (adapters + training scripts) |
| Classical CV | OpenCV, NumPy, Pillow, scikit-learn (explicitly labeled morphometric fallback) |
| Background Jobs | Celery + Redis broker/backend with `ThreadPoolExecutor` fallback |
| Reporting | ReportLab PDF reports, Matplotlib embedded charts, structured CSV export |
| Deployment | Docker Compose (Postgres, Redis, FastAPI, Celery worker, Nginx) + Windows `.bat` launchers |

### Canonical Morphological Class Palette

| ID | Category | Color | Hex |
| :---: | :--- | :--- | :---: |
| 0 | Background | Black | `#000000` |
| 1 | Sphere | Red | `#EF4444` |
| 2 | Fragment | Blue | `#3B82F6` |
| 3 | Fibre | Yellow | `#EAB308` |
| 4 | Film | Green | `#22C55E` |
| 5 | Foam | Purple | `#A855F7` |

---

## III. Methodology

### A. MNv4-Conv-M-FPN (P2 + Boundary-Aware) Architecture

The encoder adopts MobileNetV4-inspired Universal Inverted Bottleneck (UIB) blocks [5]:
- **Stem**: `3 → 32` (stride 2) `→ 48` (stride 1), Conv-BN-SiLU.
- **C2 (stride 4, 48 ch)**: 2× UIB (`expand=3`, `k_start=3, k_mid=3`).
- **C3 (stride 8, 96 ch)**: 3× UIB (`expand=4`, `k_mid ∈ {5, 3, 3}`).
- **C4 (stride 16, 160 ch)**: 3× UIB (`expand=4`, `k_mid ∈ {5, 5, 3}`).
- **C5 (stride 32, 256 ch)**: 2× UIB (`expand=4`, `k_mid ∈ {5, 3}`).

Lateral $1\times 1$ projections map all stages to $d_{\text{fpn}} = 128$, fused top-down and upsampled onto the **P2 (stride 4)** grid ($4 \times 128 = 512 \rightarrow 128$ channels with `Dropout2d(0.1)`). A boundary head predicts edge logits $\mathbf{Z}_b$, whose sigmoid map $\mathbf{A}_b = \sigma(\mathbf{Z}_b)$ concatenates with the fused features before the final 6-class segmentation head:

$$\mathcal{L} = \mathcal{L}_{\mathrm{CE}}(\mathbf{Z}_s, \mathbf{Y}) + 1.0 \cdot \mathcal{L}_{\mathrm{Dice}}(\mathbf{Z}_s, \mathbf{Y}) + 0.5 \cdot \mathcal{L}_{\mathrm{BCE}}(\mathbf{Z}_b, \mathbf{B})$$

### B. Class-Aware Augmentation
Patches containing rare or thin morphologies (`Fibre`, `Film`, `Foam`) receive elevated augmentation probabilities (`p = 0.85` vs `0.50` for lossless flips and discrete 90° rotations; `p = 0.65` vs `0.35` for illumination jitter $\alpha \in [0.85, 1.15]$, $\beta \in [-14, 14]$).

### C. Calibration-Safe Morphometrics
When optical calibration $s > 0$ ($\mu\text{m}/\text{px}$) is provided:

$$A_{\mu\text{m}^2,i} = A_{\text{px},i} \cdot s^2, \qquad d_{\text{eq},i} = \sqrt{\frac{4 A_{\mu\text{m}^2,i}}{\pi}}$$

Without calibration, physical measurements remain strictly `null` and reports display pixel area (`px²`).

### D. Explicitly Labeled Classical CV Fallback Engine
Using OpenCV [10], flat-field background subtraction, HSV saturation boosting, Otsu thresholding [9], and contour geometry (`aspect_ratio`, `circularity`, `solidity`, `interior_std`, `Laplacian texture energy`, `ring contrast`), the fallback engine analyzes real uploaded images immediately when PyTorch/weights are unavailable and labels every result **`CLASSICAL CV — OpenCV`**.

---

## IV. Full-Stack Security, Demo Segregation, and Reporting

- **18 Normalized Database Tables**: `roles`, `permissions`, `role_permissions`, `laboratories`, `users`, `research_projects`, `samples`, `microscopic_images`, `model_configurations`, `analysis_jobs`, `detection_results`, `detected_particles`, `segmentation_results`, `analysis_metrics`, `demo_datasets`, `demo_results`, `reports`, and `audit_logs`.
- **5-Role RBAC**: `SUPER_ADMIN`, `LABORATORY_ADMIN`, `RESEARCHER`, `LAB_TECHNICIAN`, and `VIEWER` enforced via `bcrypt` (12 rounds), HS256 JWT access/refresh tokens, laboratory scoping, and 27 granular permission codes.
- **Quick Demo Mode**: 12 precomputed synthetic microscopy samples (60 PNG assets) isolated in `demo_datasets`/`demo_results` and unmistakably labeled **`DEMO DATA`**.
- **Scientific Reports**: ReportLab PDFs with mode banner, metadata table, 2×2 visual comparison grid, Matplotlib bar/pie charts, particle tables, and CSV export.

---

## V. Evaluation Status & Verified Results

### A. Deep-Learning Benchmark Schema (Honest Status)

| Module | Metric | Value | Status |
| :--- | :--- | :---: | :---: |
| YOLO Detection | Precision / Recall / F1 | TBD | `NOT EVALUATED` |
| YOLO Detection | mAP@0.5 | TBD | `NOT EVALUATED` |
| YOLO Detection | mAP@0.5:0.95 | TBD | `NOT EVALUATED` |
| MNv4-Conv-M-FPN | Mean IoU (mIoU) | TBD | `NOT EVALUATED` |
| MNv4-Conv-M-FPN | Dice Coefficient | TBD | `NOT EVALUATED` |
| MNv4-Conv-M-FPN | Boundary F1 (2 px tol.) | TBD | `NOT EVALUATED` |

*No artificial accuracy percentages are fabricated. Train using `train_yolo.py` and `train_mnv4_fpn.py` on annotated ground-truth datasets to populate these values.*

### B. Verified System & Automated Test Results

| Verification Check | Observed Result |
| :--- | :--- |
| Alembic initial schema migration | Passed (18 domain tables + `alembic_version`) |
| End-to-end `pytest` suite | **6/6 passed** (`16.36s`) |
| 5-role RBAC enforcement | Unauthorized API calls returned HTTP `403` |
| `engine=trained` honesty check | Returned `model_not_configured` (0 fake boxes) |
| `engine=auto` OpenCV CV check | Processed real PNG, detected ≥ 2 particles, valid masks |
| Quick Demo assets & isolation | 12 samples (60 PNGs), tagged `DEMO DATA` |
| PDF & CSV export verification | Valid `%PDF-` stream & labeled CSV verified |
| Evaluator math unit tests | Det. F1 = `1.0`, Seg. mIoU ∈ `[0.80, 0.85]` |
| Frontend TS + Vite production build | Passed (2,079 modules, `4.96s`, 0 errors) |

---

## VI. Limitations & Future Work

1. **Neural Weight Training & Ablations**: Requires labeled ground-truth datasets to populate Table V.A and run ablation studies on P2 fusion, boundary-aware loss, and class-aware augmentation.
2. **Classical CV Limits**: Heuristic OpenCV classification is sensitive to overlapping particles and low-contrast organic clutter compared to trained neural models.
3. **Spectroscopic Confirmation**: Coupling visual morphology with μ-FTIR or Raman spectra will enable polymer-type identification (PE, PP, PET, PS).

---

## References

1. R. C. Thompson *et al.*, "Lost at Sea: Where Is All the Plastic?," *Science*, vol. 304, no. 5672, p. 838, 2004.
2. J. Redmon *et al.*, "You Only Look Once: Unified, Real-Time Object Detection," in *Proc. CVPR*, 2016, pp. 779–788.
3. O. Ronneberger, P. Fischer, and T. Brox, "U-Net: Convolutional Networks for Biomedical Image Segmentation," in *Proc. MICCAI*, 2015, pp. 234–241.
4. T.-Y. Lin *et al.*, "Feature Pyramid Networks for Object Detection," in *Proc. CVPR*, 2017, pp. 2117–2125.
5. D. Qin *et al.*, "MobileNetV4: Universal Models for the Mobile Ecosystem," in *Proc. ECCV*, 2024.
6. F. Milletari, N. Navab, and S.-A. Ahmadi, "V-Net: Fully Convolutional Neural Networks for Volumetric Medical Image Segmentation," in *Proc. 3DV*, 2016, pp. 565–571.
7. C. H. Sudre *et al.*, "Generalised Dice Overlap as a Deep Learning Loss Function for Highly Unbalanced Segmentations," in *DLMIA*, 2017, pp. 240–248.
8. G. Csurka, D. Larlus, and F. Perronnin, "What is a Good Evaluation Measure for Semantic Segmentation?," in *Proc. BMVC*, 2013.
9. N. Otsu, "A Threshold Selection Method from Gray-Level Histograms," *IEEE Trans. Syst., Man, Cybern.*, vol. 9, no. 1, pp. 62–66, Jan. 1979.
10. G. Bradski, "The OpenCV Library," *Dr. Dobb's J. Softw. Tools*, vol. 25, no. 11, pp. 120–123, 2000.
