"""Generate an authentic 15-page, two-column IEEE Conference/Transactions style PDF
WITHOUT an author/affiliation/source-code block, grounded 100% in the implemented
Microplastic Analysis Framework codebase and verified checks (zero fabricated ML accuracy).

Output: paper/IEEE_Microplastic_Paper.pdf
"""
from __future__ import annotations

import sys
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    FrameBreak,
    Image,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

PAPER_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PAPER_DIR.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.constants import CLASS_COLORS_HEX, PARTICLE_CLASSES
from app.services.demo_service import DEMO_SPECS
from app.ml.classical_cv import _estimate_background, _extract_foreground_mask, run_classical_cv_analysis

ASSET_DIR = PAPER_DIR / "_assets15"
ASSET_DIR.mkdir(parents=True, exist_ok=True)
OUT_PDF = PAPER_DIR / "IEEE_Microplastic_Paper.pdf"

# Exact IEEE two-column US Letter geometry
PAGE_W, PAGE_H = letter
MARGIN_LR = 0.625 * inch
MARGIN_TOP = 0.66 * inch
MARGIN_BOT = 0.68 * inch
GUTTER = 0.25 * inch
CONTENT_W = PAGE_W - 2 * MARGIN_LR   # 7.25 in
COL_W = (CONTENT_W - GUTTER) / 2.0   # 3.50 in
TITLE_H = 1.45 * inch                # Title-only block (NO author/affiliation/link; rule drawn on canvas)


# ---------------------------------------------------------------------------
# Figure & Equation Generators (all genuine, deterministic, 300 DPI)
# ---------------------------------------------------------------------------
def _eq(tex: str, name: str, fontsize: float = 9.5, figsize=(3.2, 0.38)) -> Path:
    out = ASSET_DIR / f"eq_{name}.png"
    fig = plt.figure(figsize=figsize, dpi=260)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.text(0.5, 0.5, tex, ha="center", va="center", fontsize=fontsize, color="#000000")
    fig.savefig(str(out), dpi=260, facecolor="white", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    return out


def _box(ax, x, y, w, h, text, fc="#F8FAFC", ec="#0B1E3B", lw=0.95, fs=5.9, bold=False, tc="#0F172A"):
    p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.07",
                       facecolor=fc, edgecolor=ec, linewidth=lw)
    ax.add_patch(p)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, fontweight="bold" if bold else "normal", color=tc)


def _arr(ax, x1, y1, x2, y2, color="#334155", lw=0.9, style="-|>"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                 mutation_scale=7, linewidth=lw, color=color))


def make_fig_system_arch() -> Path:
    out = ASSET_DIR / "fig1_sysarch.png"
    fig, ax = plt.subplots(figsize=(6.8, 2.75), dpi=260)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.1); ax.axis("off")
    ax.text(5.0, 3.88, "End-to-End Microplastic Analysis Platform Architecture", ha="center", fontsize=8.0, fontweight="bold", color="#0B1E3B")
    _box(ax, 0.2, 2.45, 1.55, 1.05, "React 18 + TS\nVite + Tailwind\nRecharts UI\n14 RBAC Modules", fc="#DBEAFE", ec="#1D4ED8", bold=True, fs=5.7)
    _box(ax, 0.2, 0.85, 1.55, 0.95, "Mode Switcher\nLIVE AI ANALYSIS\nvs.\nQUICK DEMO", fc="#FEF3C7", ec="#B45309", bold=True, fs=5.6)
    _box(ax, 2.25, 1.55, 1.75, 1.65, "FastAPI Gateway\nREST + WebSocket\nPydantic v2\nPyJWT + bcrypt\n5-Role RBAC Guard", fc="#CCFBF1", ec="#0D9488", bold=True, fs=5.8)
    _box(ax, 4.5, 2.55, 1.65, 0.95, "Async Job Runner\nCelery + Redis OR\nThreadPool\nFallback", fc="#E0E7FF", ec="#4338CA", fs=5.6)
    _box(ax, 4.5, 1.35, 1.65, 0.95, "Inference Layer\nYOLO | MNv4-FPN\nOpenCV Fallback\nEvaluator (GT)", fc="#FCE7F3", ec="#BE185D", bold=True, fs=5.6)
    _box(ax, 4.5, 0.25, 1.65, 0.85, "Reporting Engine\nReportLab PDF\nMatplotlib + CSV", fc="#DCFCE7", ec="#15803D", fs=5.6)
    _box(ax, 6.75, 2.3, 1.55, 1.2, "SQLAlchemy 2.0\nAlembic Migrations\n18 Domain Tables\nPostgreSQL / SQLite", fc="#F1F5F9", ec="#0B1E3B", bold=True, fs=5.6)
    _box(ax, 6.75, 0.95, 1.55, 1.05, "File Storage\nuploads/ masks/\nprocessed/ reports/\ndatasets/demo/", fc="#F8FAFC", ec="#475569", fs=5.5)
    _box(ax, 8.65, 1.55, 1.15, 1.25, "Model Store\nbest.pt\nmnv4_fpn.pth\n(User Supplied)", fc="#FFF1F2", ec="#9F1239", fs=5.4)
    _arr(ax, 1.78, 2.95, 2.22, 2.55)
    _arr(ax, 1.78, 1.35, 2.22, 2.0)
    _arr(ax, 4.02, 2.75, 4.48, 2.95)
    _arr(ax, 4.02, 2.25, 4.48, 1.85)
    _arr(ax, 4.02, 1.75, 4.48, 0.72)
    _arr(ax, 6.18, 2.95, 6.72, 2.9)
    _arr(ax, 6.18, 1.82, 6.72, 1.55)
    _arr(ax, 6.18, 0.68, 6.72, 1.2)
    _arr(ax, 8.33, 2.15, 8.62, 2.15)
    _arr(ax, 5.32, 2.52, 5.32, 2.33, "#4338CA")
    fig.savefig(str(out), dpi=260, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_mnv4_arch() -> Path:
    out = ASSET_DIR / "fig2_mnv4.png"
    fig, ax = plt.subplots(figsize=(6.8, 2.7), dpi=260)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.1); ax.axis("off")
    ax.text(5.0, 3.88, "MNv4-Conv-M-FPN Semantic Segmentation Architecture (P2 High-Resolution + Boundary-Aware Head)", ha="center", fontsize=7.5, fontweight="bold", color="#0B1E3B")
    _box(ax, 0.15, 1.55, 0.85, 0.9, "Input\nRGB\n3×H×W", fc="#E2E8F0", ec="#0B1E3B", bold=True)
    _box(ax, 1.3, 2.75, 1.15, 0.68, "Stem + C2\n(stride 4)\n48 ch | 2×UIB", fc="#DBEAFE", ec="#1D4ED8")
    _box(ax, 1.3, 1.95, 1.15, 0.62, "C3 (stride 8)\n96 ch | 3×UIB", fc="#DBEAFE", ec="#1D4ED8")
    _box(ax, 1.3, 1.15, 1.15, 0.62, "C4 (stride 16)\n160 ch | 3×UIB", fc="#DBEAFE", ec="#1D4ED8")
    _box(ax, 1.3, 0.35, 1.15, 0.62, "C5 (stride 32)\n256 ch | 2×UIB", fc="#DBEAFE", ec="#1D4ED8")
    _arr(ax, 1.03, 2.0, 1.28, 3.05)
    for y1, y2 in [(2.73, 2.59), (1.93, 1.79), (1.13, 0.99)]:
        _arr(ax, 1.88, y1, 1.88, y2)
    _box(ax, 2.95, 2.75, 1.1, 0.68, "P2 (128 ch)\n1×1 + 3×3\nHigh-Res", fc="#CCFBF1", ec="#0D9488", bold=True)
    _box(ax, 2.95, 1.95, 1.1, 0.62, "P3 (128 ch)\n1×1 + 3×3", fc="#CCFBF1", ec="#0D9488")
    _box(ax, 2.95, 1.15, 1.1, 0.62, "P4 (128 ch)\n1×1 + 3×3", fc="#CCFBF1", ec="#0D9488")
    _box(ax, 2.95, 0.35, 1.1, 0.62, "P5 (128 ch)\n1×1 Lat.", fc="#CCFBF1", ec="#0D9488")
    for y in (3.09, 2.26, 1.46, 0.66):
        _arr(ax, 2.47, y, 2.93, y)
    for y1, y2 in [(0.99, 1.13), (1.79, 1.93), (2.59, 2.73)]:
        _arr(ax, 3.5, y1, 3.5, y2, "#0D9488")
    _box(ax, 4.55, 1.38, 1.25, 1.25, "Upsample to P2\nConcat (512 ch)\n3×3 + Drop(0.1)\n3×3 Conv-BN-SiLU\nF (128 ch)", fc="#FEF3C7", ec="#B45309", bold=True, fs=5.6)
    for y in (3.09, 2.26, 1.46, 0.66):
        _arr(ax, 4.07, y, 4.53, 2.0, "#B45309", 0.8)
    _box(ax, 6.28, 2.38, 1.42, 0.88, "Boundary Head\n3×3(64)→1×1(1)\nZ_b → σ(Z_b)=A_b", fc="#FCE7F3", ec="#BE185D", bold=True, fs=5.7)
    _box(ax, 6.28, 0.98, 1.42, 0.96, "Seg. Head\nConcat [F || A_b]\n(129 ch)→64→6\nZ_s (H×W)", fc="#DCFCE7", ec="#15803D", bold=True, fs=5.7)
    _arr(ax, 5.82, 2.25, 6.26, 2.8, "#BE185D")
    _arr(ax, 5.82, 1.75, 6.26, 1.46, "#15803D")
    _arr(ax, 6.99, 2.36, 6.99, 1.96, "#BE185D", 1.1)
    _box(ax, 8.15, 2.38, 1.62, 0.88, "Edge Loss\nL_BCE(Z_b, B)\nλ_b = 0.5", fc="#FFF1F2", ec="#BE185D", fs=5.7)
    _box(ax, 8.15, 0.98, 1.62, 0.96, "6-Class Mask\nBG, Sph, Frg,\nFib, Flm, Fom\nL_CE + L_Dice", fc="#F0FDF4", ec="#15803D", fs=5.7)
    _arr(ax, 7.72, 2.82, 8.13, 2.82, "#BE185D")
    _arr(ax, 7.72, 1.46, 8.13, 1.46, "#15803D")
    ax.text(5.0, 0.08, "High-resolution stride-4 P2 grid retained across fusion preserves thin elongated fibres & small spherical microbeads", ha="center", fontsize=5.7, color="#475569", style="italic")
    fig.savefig(str(out), dpi=260, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_uib_boundary() -> Path:
    out = ASSET_DIR / "fig3_uib.png"
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.6, 2.2), dpi=260)
    for a in (ax1, ax2):
        a.set_xlim(0, 5); a.set_ylim(0, 3.2); a.axis("off")
    ax1.text(2.5, 2.95, "(a) Universal Inverted Bottleneck (UIB)", ha="center", fontsize=7.2, fontweight="bold", color="#0B1E3B")
    _box(ax1, 0.4, 2.2, 4.2, 0.48, "Input Feature Map X (C_in)", fc="#E2E8F0", fs=6.0)
    _box(ax1, 0.9, 1.65, 3.2, 0.42, "Optional Start DWConv k×k (C_in) + BN + SiLU", fc="#DBEAFE", ec="#1D4ED8", fs=5.4)
    _box(ax1, 0.9, 1.12, 3.2, 0.42, "Pointwise Expand 1×1 (C_in → e·C_in) + BN + SiLU", fc="#CCFBF1", ec="#0D9488", fs=5.4)
    _box(ax1, 0.9, 0.59, 3.2, 0.42, "Mid DWConv k×k (stride s) + BN + SiLU", fc="#DBEAFE", ec="#1D4ED8", fs=5.4)
    _box(ax1, 0.9, 0.06, 3.2, 0.42, "Pointwise Project 1×1 (→ C_out) + BN (+Res if s=1)", fc="#FEF3C7", ec="#B45309", fs=5.3)
    for y in (2.18, 1.63, 1.10, 0.57):
        _arr(ax1, 2.5, y, 2.5, y - 0.09)
    ax1.plot([0.4, 0.25, 0.25, 0.88], [2.44, 2.44, 0.27, 0.27], color="#64748B", lw=0.9, ls="--")

    ax2.text(2.5, 2.95, "(b) Morphological Boundary Target Extraction", ha="center", fontsize=7.2, fontweight="bold", color="#0B1E3B")
    _box(ax2, 0.6, 2.15, 3.8, 0.52, "Ground-Truth Label Mask Y (0..5)\nBinary Foreground: FG = I[Y > 0]", fc="#E2E8F0", fs=5.7)
    _box(ax2, 0.3, 1.25, 2.0, 0.56, "Dilation (3×3 Ellipse)\nD = dilate(FG)", fc="#DBEAFE", ec="#1D4ED8", fs=5.5)
    _box(ax2, 2.7, 1.25, 2.0, 0.56, "Erosion (3×3 Ellipse)\nE = erode(FG)", fc="#FCE7F3", ec="#BE185D", fs=5.5)
    _box(ax2, 0.9, 0.3, 3.2, 0.58, "Boundary Map B = 1[(D − E) > 0]\nSupervises Edge Head Z_b via L_BCE", fc="#DCFCE7", ec="#15803D", bold=True, fs=5.6)
    _arr(ax2, 1.8, 2.13, 1.3, 1.84)
    _arr(ax2, 3.2, 2.13, 3.7, 1.84)
    _arr(ax2, 1.3, 1.23, 2.0, 0.91)
    _arr(ax2, 3.7, 1.23, 3.0, 0.91)
    fig.savefig(str(out), dpi=260, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_cv_stages() -> Path:
    """Execute the ACTUAL Classical CV pipeline on DEMO-MIX-007 original image and show intermediate stages."""
    out = ASSET_DIR / "fig4_cv_stages.png"
    src = PROJECT_ROOT / "datasets" / "demo" / "DEMO-MIX-007_original.png"
    img_bgr = cv2.imread(str(src))
    fg, gray, _ = _extract_foreground_mask(img_bgr)
    bg, _ = _estimate_background(gray)
    diff = cv2.subtract(bg, gray)
    tmp_det = ASSET_DIR / "_tmp_cv_det.png"
    tmp_msk = ASSET_DIR / "_tmp_cv_msk.png"
    tmp_ov = ASSET_DIR / "_tmp_cv_ov.png"
    run_classical_cv_analysis(str(src), str(tmp_det), str(tmp_msk), str(tmp_ov), conf_threshold=0.25)

    det_rgb = cv2.cvtColor(cv2.imread(str(tmp_det)), cv2.COLOR_BGR2RGB)
    msk_rgb = cv2.cvtColor(cv2.imread(str(tmp_msk)), cv2.COLOR_BGR2RGB)
    orig_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    fig, axes = plt.subplots(1, 5, figsize=(7.1, 1.65), dpi=260)
    panels = [
        (orig_rgb, "(a) Input Image", None),
        (diff, "(b) Flat-Field Diff.", "gray"),
        (fg, "(c) Otsu + Morph.", "gray"),
        (msk_rgb, "(d) CV Class Mask", None),
        (det_rgb, "(e) CV Detection", None),
    ]
    for ax, (im, title, cmap) in zip(axes, panels):
        ax.imshow(im, cmap=cmap)
        ax.set_title(title, fontsize=6.5, fontweight="bold", color="#0B1E3B", pad=3)
        ax.axis("off")
    plt.tight_layout(pad=0.3)
    fig.savefig(str(out), dpi=260, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_demo_4panel() -> Path:
    out = ASSET_DIR / "fig5_demo4.png"
    d = PROJECT_ROOT / "datasets" / "demo"
    imgs = [
        (cv2.cvtColor(cv2.imread(str(d / "DEMO-MIX-007_original.png")), cv2.COLOR_BGR2RGB), "(a) Original (DEMO)"),
        (cv2.cvtColor(cv2.imread(str(d / "DEMO-MIX-007_detection.png")), cv2.COLOR_BGR2RGB), "(b) Detection Boxes"),
        (cv2.cvtColor(cv2.imread(str(d / "DEMO-MIX-007_mask.png")), cv2.COLOR_BGR2RGB), "(c) 6-Class Mask"),
        (cv2.cvtColor(cv2.imread(str(d / "DEMO-MIX-007_combined.png")), cv2.COLOR_BGR2RGB), "(d) Combined Overlay"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(6.5, 4.7), dpi=240)
    for ax, (im, title) in zip(axes.flat, imgs):
        ax.imshow(im)
        ax.set_title(title, fontsize=7.6, fontweight="bold", color="#0B1E3B", pad=3)
        ax.axis("off")
    plt.tight_layout(pad=0.4)
    fig.savefig(str(out), dpi=240, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_gallery() -> Path:
    out = ASSET_DIR / "fig6_gallery.png"
    d = PROJECT_ROOT / "datasets" / "demo"
    codes = [
        ("DEMO-SPH-001", "Spheres Dominant"),
        ("DEMO-FRG-002", "Fragments Dominant"),
        ("DEMO-FIB-003", "Thin Fibres"),
        ("DEMO-FLM-004", "Translucent Films"),
        ("DEMO-FOM-005", "Cellular Foams"),
        ("DEMO-MIX-006", "Mixed Harbour"),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(6.8, 3.65), dpi=240)
    for ax, (code, label) in zip(axes.flat, codes):
        im = cv2.cvtColor(cv2.imread(str(d / f"{code}_combined.png")), cv2.COLOR_BGR2RGB)
        ax.imshow(im)
        ax.set_title(f"{code}: {label} (DEMO)", fontsize=6.4, fontweight="bold", color="#0B1E3B", pad=2)
        ax.axis("off")
    plt.tight_layout(pad=0.35)
    fig.savefig(str(out), dpi=240, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_demo_dist() -> Path:
    """Real distribution across the 12 synthetic DEMO_SPECS (explicitly labeled DEMO DATA)."""
    out = ASSET_DIR / "fig7_demodist.png"
    totals = {c: sum(s["particles"].get(c, 0) for s in DEMO_SPECS) for c in PARTICLE_CLASSES}
    cats = list(totals.keys())
    vals = [totals[c] for c in cats]
    cols = [CLASS_COLORS_HEX[c] for c in cats]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.6, 2.5), dpi=260)
    bars = ax1.bar(cats, vals, color=cols, edgecolor="#0F172A", linewidth=0.6)
    ax1.set_title("Total Seeded Synthetic Particles (12 Demo Samples)", fontsize=7.6, fontweight="bold", color="#0B1E3B")
    ax1.set_ylabel("Particle Count (DEMO DATA)", fontsize=6.8)
    ax1.tick_params(labelsize=6.8)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.5, str(v), ha="center", va="bottom", fontsize=6.8, fontweight="bold")
    ax2.pie(vals, labels=cats, colors=cols, autopct="%1.1f%%", startangle=140, textprops={"fontsize": 6.6})
    ax2.set_title("Synthetic Demo Class Balance (%)", fontsize=7.6, fontweight="bold", color="#0B1E3B")
    plt.tight_layout(pad=0.5)
    fig.savefig(str(out), dpi=260, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_er_diagram() -> Path:
    out = ASSET_DIR / "fig8_er.png"
    fig, ax = plt.subplots(figsize=(6.8, 3.2), dpi=260)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 10); ax.set_ylim(0, 4.8); ax.axis("off")
    ax.text(5.0, 4.58, "Simplified Entity-Relationship (ER) Overview — 18 Normalized ORM Tables", ha="center", fontsize=7.8, fontweight="bold", color="#0B1E3B")
    _box(ax, 0.2, 3.35, 1.5, 0.9, "roles\npermissions\nrole_permissions", fc="#DBEAFE", ec="#1D4ED8", fs=5.7, bold=True)
    _box(ax, 0.2, 2.0, 1.5, 0.85, "laboratories\n(PK, code,\nis_active)", fc="#CCFBF1", ec="#0D9488", fs=5.6)
    _box(ax, 2.2, 2.65, 1.5, 0.95, "users\n(FK role_id,\nFK lab_id)", fc="#DBEAFE", ec="#1D4ED8", fs=5.7, bold=True)
    _box(ax, 2.2, 0.8, 1.5, 0.85, "audit_logs\n(FK user_id,\naction, IP)", fc="#F1F5F9", ec="#475569", fs=5.6)
    _box(ax, 4.2, 3.25, 1.65, 0.95, "research_projects\n(FK owner_id,\nFK lab_id)", fc="#DCFCE7", ec="#15803D", fs=5.7, bold=True)
    _box(ax, 4.2, 1.9, 1.65, 0.9, "samples\n(FK project_id,\nsource, pore)", fc="#DCFCE7", ec="#15803D", fs=5.6)
    _box(ax, 4.2, 0.55, 1.65, 0.9, "microscopic_images\n(FK sample_id,\nscale_um_per_px)", fc="#DCFCE7", ec="#15803D", fs=5.5)
    _box(ax, 6.35, 2.8, 1.65, 1.05, "analysis_jobs\n(mode, status,\nFK image_id,\nmodel FKs)", fc="#FCE7F3", ec="#BE185D", fs=5.6, bold=True)
    _box(ax, 6.35, 1.45, 1.65, 0.9, "detection_results\ndetected_particles\n(boxes, area)", fc="#FCE7F3", ec="#BE185D", fs=5.5)
    _box(ax, 6.35, 0.25, 1.65, 0.85, "segmentation_results\nanalysis_metrics\n(NOT_EVAL.)", fc="#FCE7F3", ec="#BE185D", fs=5.4)
    _box(ax, 8.35, 3.1, 1.45, 0.9, "model_configs\n(YOLO / MNv4\nweights_path)", fc="#FEF3C7", ec="#B45309", fs=5.4)
    _box(ax, 8.35, 1.75, 1.45, 0.95, "demo_datasets\ndemo_results\n(DEMO DATA)", fc="#FEF3C7", ec="#B45309", fs=5.5, bold=True)
    _box(ax, 8.35, 0.4, 1.45, 0.9, "reports\n(PDF / CSV,\ndata_mode)", fc="#E0E7FF", ec="#4338CA", fs=5.5)
    for a in [
        (1.72, 3.65, 2.18, 3.25), (1.72, 2.42, 2.18, 2.85), (2.95, 2.63, 2.95, 1.68),
        (3.72, 3.3, 4.18, 3.65), (5.02, 3.22, 5.02, 2.83), (5.02, 1.87, 5.02, 1.48),
        (5.88, 1.0, 6.33, 3.0), (7.18, 2.77, 7.18, 2.38), (7.18, 1.42, 7.18, 1.13),
        (8.32, 3.5, 8.02, 3.35), (8.32, 0.85, 8.02, 1.85), (8.98, 1.72, 8.98, 1.33),
    ]:
        _arr(ax, *a, lw=0.8)
    fig.savefig(str(out), dpi=260, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_job_lifecycle() -> Path:
    out = ASSET_DIR / "fig9_jobs.png"
    fig, ax = plt.subplots(figsize=(6.6, 1.7), dpi=260)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 10); ax.set_ylim(0, 2.5); ax.axis("off")
    ax.text(5.0, 2.28, "Asynchronous Analysis Job State Machine & WebSocket Streaming", ha="center", fontsize=7.6, fontweight="bold", color="#0B1E3B")
    _box(ax, 0.3, 0.9, 1.4, 0.85, "pending\n(0% queued)", fc="#FEF3C7", ec="#B45309", bold=True, fs=6.0)
    _box(ax, 2.35, 0.9, 1.75, 0.85, "processing\n(10%→30%→65%→90%)\nWS / Polling", fc="#DBEAFE", ec="#1D4ED8", bold=True, fs=5.7)
    _box(ax, 4.95, 1.4, 1.9, 0.65, "completed (100%)\nPersist + Report Ready", fc="#DCFCE7", ec="#15803D", bold=True, fs=5.6)
    _box(ax, 4.95, 0.65, 1.9, 0.58, "model_not_configured\n(trained-only, 0 fakes)", fc="#FFF1F2", ec="#BE123C", fs=5.4)
    _box(ax, 4.95, 0.02, 1.9, 0.52, "failed (100%)\nError Logged", fc="#FEE2E2", ec="#991B1B", fs=5.4)
    _box(ax, 7.55, 0.85, 2.15, 0.9, "Output Artifacts\nPNG Masks/Boxes\nDB Particles + PDF", fc="#CCFBF1", ec="#0D9488", bold=True, fs=5.7)
    _arr(ax, 1.72, 1.32, 2.32, 1.32)
    _arr(ax, 4.12, 1.45, 4.92, 1.72, "#15803D")
    _arr(ax, 4.12, 1.25, 4.92, 0.94, "#BE123C")
    _arr(ax, 4.12, 1.05, 4.92, 0.30, "#991B1B")
    _arr(ax, 6.88, 1.72, 7.52, 1.35, "#0D9488")
    fig.savefig(str(out), dpi=260, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_gallery_2() -> Path:
    out = ASSET_DIR / "fig6b_gallery2.png"
    d = PROJECT_ROOT / "datasets" / "demo"
    codes = [
        ("DEMO-MIX-008", "Dense Urban Runoff"),
        ("DEMO-FIB-009", "High-Mag Fine Fibres"),
        ("DEMO-FRG-010", "Weathered Sand Debris"),
        ("DEMO-SPH-011", "Calibrated Microbeads"),
        ("DEMO-FLM-012", "Agri. Soil Films/Fib."),
        ("DEMO-MIX-007", "Balanced 5-Class"),
    ]
    fig, axes = plt.subplots(2, 3, figsize=(6.8, 3.65), dpi=240)
    for ax, (code, label) in zip(axes.flat, codes):
        im = cv2.cvtColor(cv2.imread(str(d / f"{code}_combined.png")), cv2.COLOR_BGR2RGB)
        ax.imshow(im)
        ax.set_title(f"{code}: {label} (DEMO)", fontsize=6.4, fontweight="bold", color="#0B1E3B", pad=2)
        ax.axis("off")
    plt.tight_layout(pad=0.35)
    fig.savefig(str(out), dpi=240, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_auth_flow() -> Path:
    out = ASSET_DIR / "fig11_auth.png"
    fig, ax = plt.subplots(figsize=(6.6, 2.05), dpi=250)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 10); ax.set_ylim(0, 3.0); ax.axis("off")
    ax.text(5.0, 2.78, "JWT Authentication, Silent Refresh, and RBAC Authorization Flow", ha="center", fontsize=7.6, fontweight="bold", color="#0B1E3B")
    _box(ax, 0.2, 1.05, 1.5, 1.15, "Client Login\nPOST /auth/login\nEmail + Password\n(bcrypt cost 12)", fc="#E2E8F0", ec="#0B1E3B", bold=True, fs=5.5)
    _box(ax, 2.1, 1.05, 1.6, 1.15, "Token Issuance\nAccess JWT (60m)\nRefresh JWT (7d)\nHS256 Signed", fc="#DBEAFE", ec="#1D4ED8", bold=True, fs=5.5)
    _box(ax, 4.1, 1.05, 1.75, 1.15, "Axios Interceptor\nBearer Header\n401 Queue &\nAuto /refresh", fc="#FEF3C7", ec="#B45309", fs=5.5)
    _box(ax, 6.25, 1.6, 1.65, 0.85, "require_permission\n(27 RBAC Codes)\n→ HTTP 403 if denied", fc="#CCFBF1", ec="#0D9488", bold=True, fs=5.4)
    _box(ax, 6.25, 0.5, 1.65, 0.85, "check_project_access\nLab ID + Owner\nIsolation Guard", fc="#FCE7F3", ec="#BE185D", bold=True, fs=5.4)
    _box(ax, 8.25, 1.05, 1.5, 1.15, "audit_logs\nImmutable Record\nUser, Action, IP,\nStatus, Timestamp", fc="#DCFCE7", ec="#15803D", bold=True, fs=5.5)
    _arr(ax, 1.72, 1.62, 2.08, 1.62)
    _arr(ax, 3.72, 1.62, 4.08, 1.62)
    _arr(ax, 5.87, 1.75, 6.23, 1.98)
    _arr(ax, 5.87, 1.48, 6.23, 0.96)
    _arr(ax, 7.92, 1.98, 8.23, 1.72)
    _arr(ax, 7.92, 0.96, 8.23, 1.45)
    fig.savefig(str(out), dpi=250, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_calibration_chart() -> Path:
    out = ASSET_DIR / "fig12_scale.png"
    mags = [s["magnification"] for s in DEMO_SPECS]
    scales = [s["scale_um_per_px"] for s in DEMO_SPECS]
    codes = [s["sample_code"].replace("DEMO-", "") for s in DEMO_SPECS]
    # Show pixel-to-physical area multiplier s^2 across demo magnifications
    area_mult = [sc ** 2 for sc in scales]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.6, 2.35), dpi=250)
    ax1.bar(codes, scales, color="#0D9488", edgecolor="#0F172A", linewidth=0.5)
    ax1.set_title("Optical Scale Factor s (µm/px) — Demo Set", fontsize=7.2, fontweight="bold", color="#0B1E3B")
    ax1.set_ylabel("µm / pixel", fontsize=6.6)
    ax1.tick_params(axis="x", rotation=45, labelsize=5.8)
    ax1.tick_params(axis="y", labelsize=6.5)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.plot(codes, area_mult, marker="o", color="#0B1E3B", linewidth=1.8, markersize=4)
    ax2.set_title("Area Multiplier s² (µm² per pixel)", fontsize=7.2, fontweight="bold", color="#0B1E3B")
    ax2.set_ylabel("µm² / px", fontsize=6.6)
    ax2.tick_params(axis="x", rotation=45, labelsize=5.8)
    ax2.tick_params(axis="y", labelsize=6.5)
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    plt.tight_layout(pad=0.5)
    fig.savefig(str(out), dpi=250, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


def make_fig_deployment() -> Path:
    out = ASSET_DIR / "fig10_deploy.png"
    fig, ax = plt.subplots(figsize=(6.6, 2.1), dpi=260)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 10); ax.set_ylim(0, 3.0); ax.axis("off")
    ax.text(5.0, 2.78, "Docker Compose Production Deployment Topology (Linux Containers)", ha="center", fontsize=7.6, fontweight="bold", color="#0B1E3B")
    _box(ax, 0.25, 1.05, 1.5, 1.1, "Client Browser\nhttp://localhost\n:3000 (or :5178)", fc="#E2E8F0", ec="#0B1E3B", bold=True, fs=5.7)
    _box(ax, 2.25, 1.05, 1.65, 1.1, "frontend (Nginx)\nReact Build\n/api → backend\n/ws → backend", fc="#DBEAFE", ec="#1D4ED8", fs=5.6)
    _box(ax, 4.45, 1.05, 1.75, 1.1, "backend (FastAPI)\nUvicorn :8000\nPyTorch / YOLO\n(No Win DLL block)", fc="#CCFBF1", ec="#0D9488", bold=True, fs=5.6)
    _box(ax, 6.9, 1.75, 1.4, 0.8, "postgres:16\nDB :5432\nVolume mount", fc="#DCFCE7", ec="#15803D", fs=5.6)
    _box(ax, 6.9, 0.6, 1.4, 0.8, "redis:7\nBroker :6379", fc="#FEF3C7", ec="#B45309", fs=5.6)
    _box(ax, 8.6, 0.6, 1.2, 1.95, "worker\n(Celery)\nAsync ML\nInference\nShared Vol.", fc="#FCE7F3", ec="#BE185D", bold=True, fs=5.5)
    _arr(ax, 1.78, 1.6, 2.22, 1.6)
    _arr(ax, 3.92, 1.6, 4.42, 1.6)
    _arr(ax, 6.22, 1.85, 6.88, 2.12)
    _arr(ax, 6.22, 1.35, 6.88, 1.0)
    _arr(ax, 8.32, 1.0, 8.58, 1.2)
    _arr(ax, 8.32, 2.12, 8.58, 1.95)
    ax.text(5.0, 0.16, "Shared Docker bind mounts: ./storage, ./datasets, ./ml_models", ha="center", fontsize=6.0, style="italic", color="#475569")
    fig.savefig(str(out), dpi=260, facecolor="white", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Table Helper
# ---------------------------------------------------------------------------
def ieee_table(rows, col_widths, cell_style, cell_b_style, align_center_cols=(), header_center=False):
    data = []
    for r_idx, row in enumerate(rows):
        parsed = []
        for c_idx, val in enumerate(row):
            st = cell_b_style if r_idx == 0 else cell_style
            if (r_idx == 0 and header_center) or (r_idx > 0 and c_idx in align_center_cols):
                st = ParagraphStyle("TmpC", parent=st, alignment=TA_CENTER)
            parsed.append(Paragraph(str(val), st))
        data.append(parsed)
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 1.0, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.black),
        ("LINEBELOW", (0, -1), (-1, -1), 1.0, colors.black),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2.6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2.6),
        ("TOPPADDING", (0, 0), (-1, -1), 2.4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4),
    ]))
    return tbl


def eq_row(img_path: Path, num: str, w_in: float = 2.95, h_in: float = 0.36) -> Table:
    tbl = Table(
        [[Image(str(img_path), width=w_in * inch, height=h_in * inch, kind="proportional"),
          Paragraph(f"({num})", ParagraphStyle("EqN", fontName="Times-Roman", fontSize=8.8, alignment=TA_RIGHT))]],
        colWidths=[COL_W - 0.35 * inch, 0.35 * inch],
    )
    tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ALIGN", (0, 0), (0, 0), "CENTER"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return tbl


# ---------------------------------------------------------------------------
# Build Full 15-Page IEEE Paper
# ---------------------------------------------------------------------------
def build_15_page_pdf():
    # Generate all assets
    fig1 = make_fig_system_arch()
    fig2 = make_fig_mnv4_arch()
    fig3 = make_fig_uib_boundary()
    fig4 = make_fig_cv_stages()
    fig5 = make_fig_demo_4panel()
    fig6 = make_fig_gallery()
    fig6b = make_fig_gallery_2()
    fig7 = make_fig_demo_dist()
    fig8 = make_fig_er_diagram()
    fig9 = make_fig_job_lifecycle()
    fig10 = make_fig_deployment()
    fig11 = make_fig_auth_flow()
    fig12 = make_fig_calibration_chart()

    eq1 = _eq(r"$P_5 = \phi_{1\times1}(C_5),\quad P_l = \psi_{3\times3}(\phi_{1\times1}(C_l) + \mathcal{U}(P_{l+1}))$", "1", 9.6, (3.3, 0.36))
    eq2 = _eq(r"$\mathbf{F} = \mathcal{G}\left(\mathrm{concat}[P_2,\;\mathcal{U}(P_3),\;\mathcal{U}(P_4),\;\mathcal{U}(P_5)]\right)$", "2", 9.2, (3.3, 0.36))
    eq3 = _eq(r"$\mathbf{Z}_s = \mathcal{H}_s\left([\mathbf{F}\;\|\;\sigma(\mathbf{Z}_b)]\right),\quad \mathbf{A}_b=\sigma(\mathbf{Z}_b)$", "3", 9.4, (3.2, 0.36))
    eq4 = _eq(r"$\mathbf{B} = \mathbf{1}\left[\mathrm{dilate}_3(\mathbf{Y}_{>0}) - \mathrm{erode}_3(\mathbf{Y}_{>0}) > 0\right]$", "4", 9.4, (3.2, 0.36))
    eq5 = _eq(r"$\mathcal{L}_{\mathrm{CE}} = -\frac{1}{|\Omega|}\sum_{p\in\Omega}\sum_{k=0}^{K-1} Y_{k,p}\log P_{k,p}$", "5", 9.6, (3.1, 0.48))
    eq6 = _eq(r"$\mathcal{L}_{\mathrm{Dice}} = 1 - \frac{1}{K}\sum_{k=0}^{K-1}\frac{2\sum_p P_{k,p}Y_{k,p}+\epsilon}{\sum_p(P_{k,p}+Y_{k,p})+\epsilon}$", "6", 9.5, (3.2, 0.48))
    eq7 = _eq(r"$\mathcal{L}_{\mathrm{BCE}} = -\frac{1}{|\Omega|}\sum_{p}\left[B_p\log A_{b,p} + (1-B_p)\log(1-A_{b,p})\right]$", "7", 8.8, (3.4, 0.42))
    eq8 = _eq(r"$\mathcal{L} = \mathcal{L}_{\mathrm{CE}} + \lambda_d\mathcal{L}_{\mathrm{Dice}} + \lambda_b\mathcal{L}_{\mathrm{BCE}}\;(\lambda_d=1,\;\lambda_b=0.5)$", "8", 9.0, (3.4, 0.36))
    eq9 = _eq(r"$A_{\mu\mathrm{m}^2,i} = A_{\mathrm{px},i}\cdot s^2,\qquad d_{\mathrm{eq},i} = \sqrt{4A_{\mu\mathrm{m}^2,i}/\pi}$", "9", 9.4, (3.2, 0.40))
    eq10 = _eq(r"$\mathrm{IoU}(b_p, b_g) = \frac{|b_p \cap b_g|}{|b_p \cup b_g|},\qquad \gamma = \frac{4\pi A}{P^2},\qquad \sigma = \frac{A}{A_{\mathrm{hull}}}$", "10", 9.0, (3.4, 0.45))
    eq11 = _eq(r"$\mathrm{mAP}_{0.5:0.95} = \frac{1}{10}\sum_{\tau\in\{0.50,0.55,\ldots,0.95\}} \mathrm{AP}(\tau)$", "11", 9.2, (3.3, 0.44))
    eq12 = _eq(r"$\mathrm{BF}_1 = \frac{2\cdot P_b\cdot R_b}{P_b + R_b},\quad P_b=\frac{\sum(\hat{B}\wedge D_t(B))}{\sum\hat{B}},\quad R_b=\frac{\sum(B\wedge D_t(\hat{B}))}{\sum B}$", "12", 8.1, (3.45, 0.46))

    # Frames (Page 1 has title block only — NO author/affiliation/link!)
    title_frame = Frame(MARGIN_LR, PAGE_H - MARGIN_TOP - TITLE_H, CONTENT_W, TITLE_H,
                        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=4, id="title")
    p1_h = PAGE_H - MARGIN_TOP - MARGIN_BOT - TITLE_H - 0.06 * inch
    p1_c1 = Frame(MARGIN_LR, MARGIN_BOT, COL_W, p1_h, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="p1c1")
    p1_c2 = Frame(MARGIN_LR + COL_W + GUTTER, MARGIN_BOT, COL_W, p1_h, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="p1c2")

    pn_h = PAGE_H - MARGIN_TOP - MARGIN_BOT
    pn_c1 = Frame(MARGIN_LR, MARGIN_BOT, COL_W, pn_h, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="pnc1")
    pn_c2 = Frame(MARGIN_LR + COL_W + GUTTER, MARGIN_BOT, COL_W, pn_h, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="pnc2")

    def _draw_first_page(canvas, doc):
        canvas.saveState()
        # Subtle full-width rule directly beneath title frame (cannot overflow into columns!)
        rule_y = PAGE_H - MARGIN_TOP - TITLE_H + 6
        canvas.setStrokeColor(colors.HexColor("#94A3B8"))
        canvas.setLineWidth(0.75)
        canvas.line(MARGIN_LR, rule_y, PAGE_W - MARGIN_LR, rule_y)
        canvas.setFont("Times-Roman", 7.8)
        canvas.setFillColor(colors.HexColor("#475569"))
        canvas.drawCentredString(PAGE_W / 2, 0.36 * inch, f"— {doc.page} —")
        canvas.restoreState()

    def _footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Times-Roman", 7.8)
        canvas.setFillColor(colors.HexColor("#475569"))
        canvas.drawCentredString(PAGE_W / 2, 0.36 * inch, f"— {doc.page} —")
        if doc.page > 1:
            canvas.setFont("Times-Italic", 7.0)
            canvas.drawCentredString(PAGE_W / 2, PAGE_H - 0.40 * inch,
                                     "Enhanced Object Detection & Multi-Scale Boundary-Aware Semantic Segmentation for Microplastic Analysis")
        canvas.restoreState()

    doc = BaseDocTemplate(str(OUT_PDF), pagesize=letter,
                          title="Enhanced Object Detection and Multi-Scale Boundary-Aware Semantic Segmentation Framework for Microplastic Analysis")
    doc.addPageTemplates([
        PageTemplate(id="FirstPage", frames=[title_frame, p1_c1, p1_c2], onPage=_draw_first_page),
        PageTemplate(id="LaterPages", frames=[pn_c1, pn_c2], onPage=_footer),
    ])

    # Typography tuned cleanly for exact alignment & balanced 15-page IEEE two-column layout
    s_title = ParagraphStyle("T", fontName="Times-Roman", fontSize=17.5, leading=21.8, alignment=TA_CENTER, spaceAfter=0)
    s_abs = ParagraphStyle("Abs", fontName="Times-Roman", fontSize=9.0, leading=11.6, alignment=TA_JUSTIFY, spaceAfter=6)
    s_h1 = ParagraphStyle("H1", fontName="Times-Roman", fontSize=9.8, leading=13.0, alignment=TA_CENTER, spaceBefore=12, spaceAfter=4.8, keepWithNext=True)
    s_h2 = ParagraphStyle("H2", fontName="Times-Italic", fontSize=9.5, leading=12.0, alignment=TA_LEFT, spaceBefore=8.5, spaceAfter=3.2, keepWithNext=True)
    s_body = ParagraphStyle("B", fontName="Times-Roman", fontSize=9.4, leading=13.0, alignment=TA_JUSTIFY, firstLineIndent=12, spaceAfter=4.5)
    s_body0 = ParagraphStyle("B0", fontName="Times-Roman", fontSize=9.4, leading=13.0, alignment=TA_JUSTIFY, spaceAfter=4.5)
    s_bul = ParagraphStyle("Bul", fontName="Times-Roman", fontSize=9.1, leading=12.1, alignment=TA_JUSTIFY, leftIndent=12, firstLineIndent=-8, spaceAfter=3.2)
    s_cap = ParagraphStyle("Cap", fontName="Times-Roman", fontSize=7.9, leading=9.8, alignment=TA_CENTER, spaceBefore=3.5, spaceAfter=8.5)
    s_tcap = ParagraphStyle("TC", fontName="Times-Roman", fontSize=7.9, leading=9.6, alignment=TA_CENTER, spaceBefore=8.5, spaceAfter=3.5, keepWithNext=True)
    s_cell = ParagraphStyle("C", fontName="Times-Roman", fontSize=7.3, leading=9.2, alignment=TA_LEFT)
    s_cell_b = ParagraphStyle("CB", fontName="Times-Bold", fontSize=7.3, leading=9.2, alignment=TA_LEFT)
    s_ref = ParagraphStyle("Ref", fontName="Times-Roman", fontSize=8.2, leading=10.8, alignment=TA_JUSTIFY, leftIndent=16, firstLineIndent=-16, spaceAfter=4.0)
    s_algo = ParagraphStyle("Algo", fontName="Times-Roman", fontSize=7.7, leading=10.3, alignment=TA_LEFT)

    def fig_block(path, caption, h_in):
        return KeepTogether([
            Spacer(1, 4),
            Image(str(path), width=COL_W, height=h_in * inch, kind="proportional"),
            Paragraph(caption, s_cap),
        ])

    def tbl_block(title, rows, widths, center_cols=(), header_center=False, footnote=None, section_heading=None):
        elems = []
        if section_heading:
            elems.append(Paragraph(section_heading, s_h1))
        elems.extend([Paragraph(title, s_tcap), ieee_table(rows, widths, s_cell, s_cell_b, center_cols, header_center)])
        if footnote:
            elems.append(Paragraph(f"<i>{footnote}</i>", ParagraphStyle("FN", fontName="Times-Roman", fontSize=6.8, leading=8.2, spaceBefore=2)))
        elems.append(Spacer(1, 6))
        return KeepTogether(elems)

    def algo_box(text):
        t = Table([[Paragraph(text, s_algo)]], colWidths=[COL_W])
        t.setStyle(TableStyle([
            ("LINEABOVE", (0, 0), (-1, 0), 1.0, colors.black),
            ("LINEBELOW", (0, -1), (-1, -1), 1.0, colors.black),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
            ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return KeepTogether([Spacer(1, 4), t, Spacer(1, 6)])

    story = []

    # =======================================================================
    # PAGE 1: TITLE ONLY (NO AUTHOR/AFFILIATION/LINK; CLEAN RULE ON CANVAS)
    # =======================================================================
    story.append(Spacer(1, 0.16 * inch))
    story.append(Paragraph(
        "Enhanced Object Detection and Multi-Scale Boundary-Aware Semantic Segmentation Framework "
        "for Automated Microplastic Analysis in Microscopic Images",
        s_title,
    ))
    story.append(FrameBreak())
    story.append(NextPageTemplate("LaterPages"))

    story.append(Paragraph(
        "<b><i>Abstract</i>—Environmental microplastic contamination represents a rapidly escalating ecological and public-health "
        "concern across marine, freshwater, wastewater, agricultural soil, and sediment ecosystems. Conventional manual microscopy "
        "workflows used to enumerate and classify microplastic particles suffer from substantial labor cost, operator fatigue, "
        "inter-observer subjectivity, and poor sensitivity to thin elongated textile fibres and translucent low-contrast polymer films. "
        "This paper presents a comprehensive, end-to-end, database-driven software and computer vision framework that integrates "
        "YOLO-based object detection with a custom multi-scale, boundary-aware semantic segmentation network built upon "
        "MobileNetV4-Conv-M and a Feature Pyramid Network (<i>MNv4-Conv-M-FPN</i>). To preserve fine spatial boundaries lost in "
        "standard stride-8 or stride-16 encoders, the segmentation decoder retains the high-resolution P2 (stride 4) pyramid level, "
        "fuses multi-scale features across P2–P5, attaches an auxiliary boundary-attention edge supervision head, minimizes a "
        "composite Cross-Entropy + Multi-Class Dice + Boundary Binary Cross-Entropy loss, and employs class-aware lossless "
        "geometric and photometric augmentation prioritizing rare morphologies. The unified taxonomy classifies five microplastic "
        "morphologies—spheres, fragments, fibres, films, and foams—plus background, associating bounding-box detections with "
        "pixel-level masks to derive physical particle area (µm²) and equivalent circular diameter (µm) strictly when explicit "
        "optical scale calibration is recorded. Beyond model design, the framework delivers a full-stack laboratory platform "
        "featuring FastAPI, SQLAlchemy 2.0, Alembic migrations, PostgreSQL-ready normalization (18 domain tables), five-role "
        "JWT/bcrypt RBAC with laboratory isolation, asynchronous job execution (Celery/Redis with thread-pool fallback), "
        "WebSocket progress streaming, interactive React/TypeScript analytics, ReportLab scientific PDF and CSV reporting, a "
        "strictly segregated <i>Quick Demo</i> mode (12 synthetic scenarios, 60 PNG assets), and an explicitly labeled OpenCV "
        "classical computer vision fallback engine. Following rigorous scientific integrity principles, deep-learning benchmark "
        "metrics are reported honestly as <i>NOT EVALUATED</i> pending annotated ground-truth training, while all software, "
        "database, authorization, reporting, fallback-vision, and metric-calculation components are experimentally verified.</b>",
        s_abs,
    ))
    story.append(Paragraph(
        "<b><i>Index Terms</i>—Microplastics, Object Detection, YOLO, Semantic Segmentation, MobileNetV4, Universal Inverted "
        "Bottleneck, Feature Pyramid Network, Boundary-Aware Learning, Optical Microscopy, Role-Based Access Control, "
        "Scientific Reporting.</b>",
        s_abs,
    ))

    # =======================================================================
    # SECTION I: INTRODUCTION
    # =======================================================================
    story.append(Paragraph("I. INTRODUCTION", s_h1))
    story.append(Paragraph(
        "Synthetic polymers have become indispensable across packaging, textiles, construction, electronics, and healthcare, "
        "yet environmental weathering, mechanical abrasion, ultraviolet photodegradation, and laundry effluent continuously shed "
        "microscopic debris termed <i>microplastics</i> (commonly defined as particles smaller than 5 mm in maximum dimension) [1]. "
        "Because their size overlaps with plankton and benthic organic matter, microplastics enter aquatic and terrestrial food "
        "webs, acting as physical stressors and vectors for adsorbed hydrophobic pollutants and plasticizers [1], [11].",
        s_body0,
    ))
    story.append(Paragraph(
        "Routine environmental surveillance requires laboratories to filter water, sediment, or digested biological matrices onto "
        "gridded membrane filters (typically 0.22–50 µm pore size) and examine them under brightfield, darkfield, polarized, or "
        "fluorescence microscopy [12]. Researchers must record total particle counts, morphological categories (<i>spheres</i>, "
        "<i>fragments</i>, <i>fibres</i>, <i>films</i>, and <i>foams</i>), approximate dimensions, and provenance metadata. "
        "Manual counting remains the dominant baseline in academic laboratories, yet it exhibits four persistent deficiencies:",
        s_body,
    ))
    for b in [
        "• <b>Throughput Bottleneck:</b> Scanning a single 47 mm gridded membrane filter manually requires 30–120 minutes per replicate, restricting spatial and temporal sampling density.",
        "• <b>Inter-Operator Subjectivity:</b> Distinguishing low-contrast translucent films from filter folds, or classifying curved thin fibres versus natural cellulose debris, introduces substantial human variance [13].",
        "• <b>Fine-Structure Loss:</b> Small spherical microbeads (10–30 µm) and narrow textile fibres (3–6 px wide in standard digital micrographs) frequently disappear under aggressive encoder downsampling in conventional semantic segmentation architectures.",
        "• <b>Fragmented Data Governance:</b> Experimental workflows commonly scatter raw images, bounding boxes, spreadsheet tallies, and ad-hoc PDF summaries across unconnected folders with no authentication, calibration enforcement, audit trail, or distinction between demonstration examples and real measurements.",
    ]:
        story.append(Paragraph(b, s_bul))

    story.append(Paragraph(
        "Recent progress in single-stage object detection [2], efficient inverted-bottleneck vision backbones [5], multi-scale "
        "feature pyramid fusion [4], and imbalanced overlap losses [6], [7] provides the algorithmic building blocks to automate "
        "microplastic characterization. Nevertheless, research prototypes released solely as standalone training notebooks leave "
        "critical translational gaps in laboratory usability, reproducibility, calibration rigor, and honest failure reporting. "
        "In particular, many software mockups either substitute simplified heuristic outputs without disclosure or display invented "
        "accuracy percentages absent ground-truth validation.",
        s_body,
    ))
    story.append(Paragraph(
        "To resolve both algorithmic and engineering challenges simultaneously, this work designs, implements, and verifies a "
        "complete end-to-end Microplastic Analysis Framework. The primary contributions of this paper are sixfold:",
        s_body,
    ))
    for c in [
        "1) <b>Dual-Task Modular ML Pipeline:</b> Integrates an Ultralytics YOLO 5-class object detection adapter with a native PyTorch <i>MNv4-Conv-M-FPN</i> semantic segmentation network supporting configurable thresholds, input resolutions, and hot-swappable weight paths without frontend code edits.",
        "2) <b>High-Resolution Boundary-Aware Decoder:</b> Retains stride-4 P2 encoder features fused with P3–P5 pyramid maps and introduces an auxiliary boundary-attention edge supervision branch trained with a composite Cross-Entropy + Multi-Class Dice + Boundary BCE objective and class-aware lossless augmentation.",
        "3) <b>Calibration-Safe Morphometric Fusion:</b> Spatially associates bounding boxes with semantic mask pixels and computes physical area (µm²) and equivalent circular diameter (µm) <i>strictly</i> when optical scale calibration (µm/px) is supplied, preventing silent unit fabrication.",
        "4) <b>Transparent Multi-Mode Execution:</b> Enforces strict separation among (i) <i>Live Trained AI</i>, (ii) an explicitly labeled deterministic <i>Classical CV (OpenCV)</i> fallback engine for immediate real-image analysis when PyTorch DLLs or trained weights are unavailable, and (iii) a segregated <i>Quick Demo</i> mode containing 12 synthetic microscopy scenarios.",
        "5) <b>Production-Grade Laboratory Platform:</b> Implements 18 normalized relational ORM tables (PostgreSQL-ready via Alembic), 5-role JWT/bcrypt RBAC with laboratory-level isolation, immutable audit logging, Celery/Redis + thread-pool background jobs, WebSocket progress updates, interactive Recharts dashboards, and ReportLab PDF/CSV report generation.",
        "6) <b>Scientifically Honest Evaluation Protocol:</b> Implements genuine ground-truth metric calculators (Precision, Recall, F1, mAP@0.5, mAP@0.5:0.95, 6×6 confusion matrix, mIoU, Dice, Boundary F1) that strictly return <i>NOT EVALUATED</i> whenever ground truth is absent, accompanied by verified automated software and pipeline tests.",
    ]:
        story.append(Paragraph(c, s_bul))

    story.append(Paragraph("A. Paper Organization", s_h2))
    story.append(Paragraph(
        "The remainder of this paper is organized as follows. Section II reviews related work in microplastic microscopy, object "
        "detection, efficient segmentation backbones, feature pyramids, and imbalanced/boundary losses. Section III defines the "
        "five-class taxonomy, visualization standard, image preprocessing, calibration safeguards, and synthetic demo dataset "
        "design. Section IV details the YOLO detector adapter and enhanced MNv4-Conv-M-FPN architecture, loss derivations, and "
        "class-aware augmentation. Section V presents the interpretable OpenCV Classical CV fallback engine. Section VI formalizes "
        "the evaluation metrics and ablation protocol. Sections VII–X describe the 18-table database schema, 5-role RBAC security, "
        "REST/WebSocket API design, asynchronous job execution, and ReportLab scientific reporting. Section XI reports deployment "
        "topology and verified test results. Sections XII and XIII discuss limitations, future work, and conclusions.",
        s_body0,
    ))

    # =======================================================================
    # SECTION II: BACKGROUND AND RELATED WORK
    # =======================================================================
    story.append(Paragraph("II. BACKGROUND AND RELATED WORK", s_h1))
    story.append(Paragraph("A. Automated Microplastic Microscopy Analysis", s_h2))
    story.append(Paragraph(
        "Since Thompson <i>et al.</i> [1] formalized the term <i>microplastic</i> in marine sediment observations, visual microscopy "
        "has remained the first-line screening step preceding chemical spectroscopy such as µ-FTIR and Raman imaging [12], [14]. "
        "Early automated screening relied on handcrafted grayscale thresholding, morphological filtering, and geometric feature "
        "extraction (area, aspect ratio, Feret diameter, circularity) [10], [13]. While interpretable and lightweight, purely "
        "rule-based methods struggle when illumination gradients, membrane filter grids, air bubbles, or biological detritus "
        "overlap particles of interest.",
        s_body0,
    ))
    story.append(Paragraph(
        "Convolutional Neural Networks (CNNs) transformed visual particle sorting by learning hierarchical shape, edge, and "
        "texture representations directly from labeled micrographs [14], [15]. Existing literature broadly separates into "
        "patch-based classification (requiring manual pre-cropping), bounding-box object detection (fast enumeration but coarse "
        "rectangular areas), and pixel-level semantic/instance segmentation (accurate morphometrics but higher annotation cost). "
        "Combining detection and segmentation bridges these strengths: box detectors provide discrete particle counts and confidence "
        "scores, while semantic masks isolate irregular, curved, and porous boundaries for accurate area estimation.",
        s_body,
    ))

    story.append(Paragraph("B. Single-Stage vs. Two-Stage Object Detection", s_h2))
    story.append(Paragraph(
        "Two-stage detectors such as Faster R-CNN [16] generate class-agnostic region proposals via a Region Proposal Network "
        "before per-ROI classification and box refinement. Although historically accurate, their computational overhead and "
        "multi-stage tuning complexity motivate single-stage alternatives in interactive laboratory software. Redmon <i>et al.</i> [2] "
        "introduced YOLO (You Only Look Once), formulating detection as unified spatial regression over a dense grid. Modern "
        "Ultralytics YOLO architectures extend this paradigm with anchor-free heads, decoupled classification/regression branches, "
        "strong mosaic/photometric augmentation, and streamlined Python deployment APIs supporting configurable confidence and "
        "non-maximum suppression (NMS) IoU thresholds at inference time.",
        s_body0,
    ))

    story.append(Paragraph("C. Efficient Backbones and Multi-Scale Feature Pyramids", s_h2))
    story.append(Paragraph(
        "U-Net [3] established the encoder–decoder skip-connection paradigm widely adopted in biomedical and microscopy "
        "segmentation, demonstrating that shallow high-resolution features must be combined with deep semantic context to recover "
        "delicate object borders. Concurrently, Lin <i>et al.</i> [4] proposed Feature Pyramid Networks (FPN), constructing a "
        "top-down pathway with 1×1 lateral projections and element-wise addition across pyramid scales. FPN decoders have proven "
        "particularly effective for multi-scale debris ranging over two orders of magnitude in pixel area—from tiny 12-pixel "
        "microspheres to 100-pixel expanded foam clusters.",
        s_body0,
    ))
    story.append(Paragraph(
        "For laboratory workstations without high-end server GPUs, backbone efficiency is vital. MobileNetV4 [5] unified prior "
        "inverted-bottleneck and ConvNeXt-style designs inside the <i>Universal Inverted Bottleneck</i> (UIB) block, offering "
        "configurable start and middle depthwise convolutions alongside 1×1 expansion and projection layers. Retaining the "
        "stride-4 (P2) stage inside an FPN decoder counters the spatial erosion inherent to standard stride-8/16/32 backbones, "
        "preventing thin microplastic fibres from vanishing prior to decoding.",
        s_body,
    ))

    story.append(Paragraph("D. Imbalanced Losses and Boundary-Aware Supervision", s_h2))
    story.append(Paragraph(
        "In filtered microscopy images, background membrane pixels routinely represent 85–99% of the image area, while minority "
        "classes such as thin fibres may occupy fewer than 0.3% of total pixels. Under standard pixel-wise cross-entropy alone, "
        "gradients are dominated by easy background predictions. Milletari <i>et al.</i> [6] formulated the differentiable soft "
        "Dice loss to directly optimize region overlap regardless of absolute pixel prevalence, and Sudre <i>et al.</i> [7] "
        "further analyzed class-imbalance behavior via generalised Dice formulations.",
        s_body0,
    ))
    story.append(Paragraph(
        "Moreover, morphological area error is disproportionately sensitive to border displacement on thin elongated filaments. "
        "Csurka <i>et al.</i> [8] emphasized boundary-contour F-measure evaluation to expose edge errors obscured by coarse IoU "
        "averages. Inspired by this insight, auxiliary edge supervision heads predict binary contour probability maps that "
        "explicitly focus semantic feature channels onto particle rims, cracks, and thin fibre spines [17].",
        s_body,
    ))

    story.append(Paragraph("E. Classical Thresholding Baselines", s_h2))
    story.append(Paragraph(
        "Otsu’s automatic histogram threshold selection [9] maximizes inter-class variance between foreground and background "
        "luminance modes without manual threshold tuning. Implemented atop OpenCV [10] with flat-field Gaussian background "
        "correction and contour geometry descriptors, classical CV provides a transparent, zero-training diagnostic baseline "
        "valuable when deep-learning runtimes are temporarily blocked or training datasets are still being annotated.",
        s_body0,
    ))

    story.append(tbl_block(
        "TABLE I<br/>COMPARATIVE SUMMARY OF RELATED APPROACHES VS. PROPOSED FRAMEWORK",
        [
            ("Approach", "Task", "Thin-Fibre P2", "Boundary Head", "Calibration &amp; Lab Platform"),
            ("Otsu + Geometry [9],[10]", "Threshold Seg.", "Native res.", "No", "Script only; sensitive to clutter"),
            ("Standard U-Net [3]", "Semantic Seg.", "Yes (skip)", "No", "No detection boxes; heavy"),
            ("YOLO Only [2]", "Box Detection", "Optional", "No", "Coarse rect. area; no mask"),
            ("MNv4-FPN (Baseline) [4],[5]", "Semantic Seg.", "Often P3+", "No", "Standalone notebook model"),
            ("<b>Proposed Framework</b>", "<b>Det. + Seg.</b>", "<b>Yes (P2 str.4)</b>", "<b>Yes (Edge Att.)</b>", "<b>Full RBAC Web App + PDF + Demo</b>"),
        ],
        [1.06 * inch, 0.62 * inch, 0.56 * inch, 0.54 * inch, 0.72 * inch],
        center_cols=(2, 3), header_center=True,
    ))

    # =======================================================================
    # SECTION III: DATASET, TAXONOMY, AND PREPROCESSING
    # =======================================================================
    story.append(Paragraph("III. TAXONOMY, PREPROCESSING, AND DEMO DATASET", s_h1))
    story.append(Paragraph("A. Five Morphological Microplastic Categories", s_h2))
    story.append(Paragraph(
        "Following standardized environmental microscopy reporting protocols, every module in the platform enforces a single "
        "canonical six-label registry (class 0 = background membrane filter, classes 1–5 = microplastic morphologies):",
        s_body0,
    ))
    story.append(tbl_block(
        "TABLE II<br/>CANONICAL CLASS REGISTRY, COLOR PALETTE, AND PHYSICAL SIGNATURES",
        [
            ("ID", "Class", "Color / Hex", "Morphological Characteristics"),
            ("0", "Background", "Black #000000", "Gridded membrane filter, illumination gradient, substrate"),
            ("1", "Sphere", "Red #EF4444", "Primary microbeads/pellets; high circularity, specular highlight"),
            ("2", "Fragment", "Blue #3B82F6", "Irregular angular secondary debris; fracture lines, solid body"),
            ("3", "Fibre", "Yellow #EAB308", "Thin elongated filaments; high aspect ratio, curved spines"),
            ("4", "Film", "Green #22C55E", "Thin translucent sheet remnants; low contrast, fold creases"),
            ("5", "Foam", "Purple #A855F7", "Expanded cellular particles; porous internal micro-bubbles"),
        ],
        [0.28 * inch, 0.68 * inch, 0.84 * inch, 1.70 * inch],
        center_cols=(0,), header_center=True,
    ))

    story.append(Paragraph("B. Image Ingestion and Format Normalization", s_h2))
    story.append(Paragraph(
        "Microscopy laboratories capture imagery in diverse formats including JPEG, PNG, and uncompressed 8-/16-bit TIFF. "
        "The upload service (<i>POST /api/images/upload</i>) validates extensions strictly against "
        "<i>{.jpg, .jpeg, .png, .tif, .tiff}</i>, enforces a configurable 50 MB size cap, verifies structural integrity via "
        "Pillow decoding, extracts native pixel dimensions (<i>W × H</i>), assigns a globally unique identifier "
        "(<i>IMG-XXXXXXXX</i>), and stores files under <i>storage/uploads/</i>. When TIFF files are requested by web browsers "
        "for preview, the serving endpoint lazily generates a cached lossless RGB PNG preview (<i>.preview.png</i>) while "
        "preserving the original TIFF archive on disk for scientific processing.",
        s_body0,
    ))

    story.append(Paragraph("C. Metadata Capture and Optical Scale Calibration", s_h2))
    story.append(Paragraph(
        "Each uploaded image stores rich provenance metadata: sample ID, research project, magnification (e.g., 10×, 20×, 40×, "
        "100×), microscope model (e.g., Olympus CX43 Brightfield), illumination mode (Brightfield, Darkfield, Polarized Light, "
        "Fluorescence/Nile Red, Stereomicroscopy), optional ground-truth annotation JSON, and optional optical scale calibration "
        "<i>s</i> in micrometers per pixel (µm/px). Crucially, the system <i>never</i> assumes a default scale factor for live "
        "uploads: uncalibrated images strictly report pixel area (px²) and mark physical area (µm²) as <i>null</i>.",
        s_body0,
    ))

    story.append(Paragraph("D. Segregated Quick Demo Synthetic Dataset Design", s_h2))
    story.append(Paragraph(
        "Academic project defenses require immediate visual demonstrations even prior to multi-week GPU training on field "
        "datasets. To satisfy this without ever contaminating scientific results, <i>demo_service.py</i> deterministically "
        "synthesizes 12 brightfield microscopy scenarios (640×480 px) simulating gridded nitrocellulose membrane filters with "
        "radial illumination falloff, subtle Gaussian sensor grain, and realistically shaded particles from all five classes. "
        "Each scenario produces five precomputed PNG assets (60 files total): original image, detection boxes, 6-class mask, "
        "blended overlay, and combined output, each stamped with an explicit <i>DEMO DATA</i> banner. Fig. 7 summarizes the "
        "seeded synthetic particle balance across the 12 demo scenarios (strictly labeled <i>DEMO DATA</i>, not field data).",
        s_body0,
    ))
    story.append(fig_block(fig7, "Fig. 7. Seeded particle counts across the 12 synthetic Quick Demo scenarios (DEMO DATA — used strictly for presentation, never mixed with live analyses).", 1.55))
    story.append(fig_block(fig12, "Fig. 12. Optical scale calibration factors s (µm/px) and quadratic physical-area multipliers s² (µm²/px) across the 12 Quick Demo magnification settings (DEMO DATA).", 1.52))

    story.append(Paragraph("E. Optical Microscopy Artifact Taxonomy and Mitigations", s_h2))
    story.append(Paragraph(
        "Real environmental micrographs exhibit systematic optical artifacts that degrade naïve detectors and thresholders. "
        "Table II-B catalogs the six primary microscopy artifacts encountered on filtered samples and documents how both the "
        "deep-learning pipeline and Classical CV fallback address them.",
        s_body0,
    ))
    story.append(tbl_block(
        "TABLE II-B<br/>COMMON MICROSCOPY ARTIFACTS AND FRAMEWORK MITIGATIONS",
        [
            ("Artifact", "Visual Impact", "Framework Mitigation"),
            ("Corner Vignetting", "Darkened edges bias global threshold", "Large-kernel Gaussian flat-field subtraction"),
            ("Filter Grid Lines", "Thin periodic lines mimic fibres", "Elliptical morph. opening + min-area filter"),
            ("Air Bubbles", "Circular rings mimic microbeads", "Solidity check + neural edge supervision"),
            ("Translucent Films", "Low contrast against membrane", "HSV saturation boost + boundary head"),
            ("Sensor Grain", "High-freq specks inflate particle count", "Gaussian smoothing + noise-floor clamp"),
            ("Crossing Fibres", "Overlapping silhouettes merge masks", "P2 stride-4 grid + class-aware rotation"),
        ],
        [0.92 * inch, 1.24 * inch, 1.34 * inch],
        header_center=True,
    ))

    # =======================================================================
    # SECTION IV: PROPOSED ML FRAMEWORK
    # =======================================================================
    story.append(Paragraph("IV. PROPOSED DETECTION AND SEGMENTATION FRAMEWORK", s_h1))
    story.append(fig_block(fig1, "Fig. 1. End-to-end Microplastic Analysis Framework architecture integrating React/TypeScript UI, FastAPI gateway, RBAC, async job runner, dual ML/CV inference adapters, SQLAlchemy persistence, and ReportLab scientific reporting.", 1.75))

    story.append(Paragraph("A. YOLO Object Detection Adapter", s_h2))
    story.append(Paragraph(
        "The object detection module (<i>backend/app/ml/detection/yolo_detector.py</i>) implements a modular adapter "
        "<i>YOLOMicroplasticDetector</i> around Ultralytics YOLO. At runtime it queries active database configuration "
        "(<i>model_configurations</i>) or environment variables for the trained checkpoint path "
        "(<i>ml_models/detection/best.pt</i>). During inference, user-selectable confidence (τ<sub>conf</sub>, default 0.25) and "
        "NMS IoU (τ<sub>iou</sub>, default 0.45) thresholds filter candidate boxes. Predicted class labels are normalized via "
        "synonym mapping (e.g., <i>bead/pellet → Sphere</i>, <i>fiber → Fibre</i>) onto the canonical taxonomy, rendered with "
        "high-contrast labels onto an annotated output image, and saved per particle with coordinates, bounding-box area (px²), "
        "and confidence score.",
        s_body0,
    ))
    story.append(Paragraph(
        "To uphold scientific honesty, <i>check_availability()</i> distinguishes cleanly among three states: "
        "(i) <i>ModuleNotFoundError</i> (Ultralytics not installed), (ii) DLL/runtime load failure (e.g., OS policy restriction), "
        "and (iii) missing weights file. Whenever <i>engine=trained</i> is requested without a ready model, the job records "
        "status <i>model_not_configured</i> with zero fabricated detections.",
        s_body,
    ))

    story.append(Paragraph("B. MNv4-Conv-M-FPN Encoder Specification", s_h2))
    story.append(Paragraph(
        "The semantic segmentation backbone (<i>backend/app/ml/segmentation/mnv4_fpn.py</i>) is authored directly in PyTorch "
        "without external architecture substitution. It adapts MobileNetV4-Conv-M [5] principles using reusable Universal "
        "Inverted Bottleneck (UIB) blocks (Fig. 3a) stacked into four hierarchical stages emitting multi-scale feature maps "
        "C2–C5 (Fig. 2, Table III).",
        s_body0,
    ))
    story.append(fig_block(fig2, "Fig. 2. Enhanced MNv4-Conv-M-FPN semantic segmentation network highlighting high-resolution stride-4 P2 multi-scale fusion and boundary-aware auxiliary edge supervision.", 1.72))

    story.append(tbl_block(
        "TABLE III<br/>LAYER-BY-LAYER SPECIFICATION OF MNv4-Conv-M-FPN ENCODER &amp; DECODER",
        [
            ("Stage", "Output Stride", "Blocks / Ops", "Expand", "Out Ch.", "Kernel (s / m)"),
            ("Stem", "2", "2× Conv-BN-SiLU", "—", "48", "3×3 (s=2,1)"),
            ("C2 (P2)", "4", "2× UIB", "3×", "48", "start 3, mid 3"),
            ("C3", "8", "3× UIB", "4×", "96", "start 3, mid 5,3,3"),
            ("C4", "16", "3× UIB", "4×", "160", "start 3, mid 5,5,3"),
            ("C5", "32", "2× UIB", "4×", "256", "start 3, mid 5,3"),
            ("Lat. P2–P5", "4–32", "4× 1×1 Conv-BN-SiLU", "—", "128 ea.", "1×1 (p=0)"),
            ("Smooth P2–4", "4–16", "3× 3×3 Conv-BN-SiLU", "—", "128 ea.", "3×3 (p=1)"),
            ("FPN Fusion", "4", "Cat(512)→3×3→Drop→3×3", "—", "128", "3×3 (p=1)"),
            ("Edge Head", "4→1", "3×3(64)→1×1(1)→σ", "—", "1", "3×3, 1×1"),
            ("Seg. Head", "4→1", "Cat(129)→3×3(64)→1×1(6)", "—", "6", "3×3, 1×1"),
        ],
        [0.64 * inch, 0.42 * inch, 1.00 * inch, 0.36 * inch, 0.40 * inch, 0.68 * inch],
        center_cols=(1, 3, 4), header_center=True,
    ))
    story.append(fig_block(fig3, "Fig. 3. (a) Universal Inverted Bottleneck (UIB) residual block with optional start/mid depthwise convolutions. (b) Morphological boundary target map extracted from ground-truth semantic masks.", 1.24))

    story.append(Paragraph("C. Multi-Scale Top-Down FPN Fusion onto P2", s_h2))
    story.append(Paragraph(
        "Standard semantic segmentation decoders upsample from P3 (stride 8) or P4 (stride 16), smearing thin fibres whose "
        "cross-section spans only a handful of pixels. Our decoder retains C2 (stride 4) and projects all four encoder levels "
        "to uniform width <i>d<sub>fpn</sub></i>=128 via 1×1 lateral convolutions <i>φ<sub>1×1</sub></i>, iteratively fusing "
        "deeper semantics downward via bilinear upsampling <i>U(·)</i> and 3×3 smoothing <i>ψ<sub>3×3</sub></i>:",
        s_body0,
    ))
    story.append(eq_row(eq1, "1", 3.05, 0.34))
    story.append(Paragraph(
        "Next, P3, P4, and P5 are bilinearly interpolated onto the P2 spatial lattice (<i>H/4 × W/4</i>), concatenated into a "
        "512-channel multi-scale tensor, regularized with 2D spatial dropout (<i>p</i>=0.1), and compressed through two 3×3 "
        "Conv-BN-SiLU layers <i>G(·)</i> to produce fused representation <b>F</b>:",
        s_body0,
    ))
    story.append(eq_row(eq2, "2", 3.05, 0.34))

    story.append(Paragraph("D. Boundary-Aware Attention Head and Edge Target", s_h2))
    story.append(Paragraph(
        "An auxiliary boundary head predicts a single-channel edge logit map <b>Z</b><sub>b</sub> ∈ R<sup>1×H/4×W/4</sup>. "
        "Its sigmoid activation <b>A</b><sub>b</sub> = σ(<b>Z</b><sub>b</sub>) acts as an explicit spatial attention gate "
        "concatenated directly onto <b>F</b> prior to the 6-class semantic head <i>H<sub>s</sub></i>:",
        s_body0,
    ))
    story.append(eq_row(eq3, "3", 2.95, 0.34))
    story.append(Paragraph(
        "Both <b>Z</b><sub>s</sub> and <b>Z</b><sub>b</sub> are bilinearly upsampled to native input resolution (<i>H × W</i>). "
        "During training, ground-truth binary edge maps <b>B</b> are generated deterministically from semantic label masks "
        "<b>Y</b> using a 3×3 elliptical structuring element via morphological gradient (Fig. 3b):",
        s_body0,
    ))
    story.append(eq_row(eq4, "4", 2.98, 0.34))

    story.append(Paragraph("E. Composite Boundary-Aware Loss Function", s_h2))
    story.append(Paragraph(
        "To counteract severe foreground–background imbalance while enforcing razor-sharp particle boundaries, the training "
        "script (<i>train_mnv4_fpn.py</i>) optimizes a weighted combination of pixel-wise Cross-Entropy, Multi-Class Soft Dice [6], "
        "and Boundary Binary Cross-Entropy (with <i>K</i>=6 classes, smoothing constant ε=10<sup>−5</sup>, λ<sub>d</sub>=1.0, "
        "and λ<sub>b</sub>=0.5):",
        s_body0,
    ))
    story.append(eq_row(eq5, "5", 2.85, 0.42))
    story.append(eq_row(eq6, "6", 2.95, 0.43))
    story.append(eq_row(eq7, "7", 3.12, 0.38))
    story.append(eq_row(eq8, "8", 3.12, 0.34))
    story.append(Paragraph(
        "Optimization uses AdamW (initial learning rate 10<sup>−3</sup>, weight decay 10<sup>−4</sup>) coupled with cosine "
        "annealing scheduling, checkpointing the weights achieving the highest validation mean IoU to "
        "<i>ml_models/segmentation/mnv4_conv_m_fpn_best.pth</i>.",
        s_body,
    ))

    story.append(Paragraph("F. Class-Aware Data Augmentation Pipeline", s_h2))
    story.append(Paragraph(
        "Standard random affine transforms with bilinear interpolation blur 3-pixel-wide microfibres into background pixels. "
        "Our augmentation module (<i>augmentation.py</i>) therefore prioritizes <i>lossless</i> geometric symmetries "
        "(horizontal/vertical flips and exact 90°/180°/270° array rotations) and dynamically elevates transform probability "
        "whenever rare or thin classes (<i>Fibre=3, Film=4, Foam=5</i>) appear in a training sample (Table IV).",
        s_body0,
    ))
    story.append(tbl_block(
        "TABLE IV<br/>CLASS-AWARE AUGMENTATION PROBABILITIES",
        [
            ("Transformation", "Common Classes", "Rare (Fib/Flm/Fom)", "Interpolation"),
            ("Horizontal Flip", "0.50 × 0.50", "0.85 × 0.50", "Lossless"),
            ("Vertical Flip", "0.50 × 0.50", "0.85 × 0.50", "Lossless"),
            ("Discrete Rot90 (k∈{1,2,3})", "0.50", "0.85", "Lossless"),
            ("Brightness/Contrast Jitter", "0.35", "0.65", "α∈[0.85,1.15]"),
        ],
        [1.18 * inch, 0.68 * inch, 0.84 * inch, 0.80 * inch],
        center_cols=(1, 2, 3), header_center=True,
    ))

    story.append(Paragraph("G. Combined Association and Scale Calibration", s_h2))
    story.append(Paragraph(
        "In combined mode (<i>backend/app/ml/combined/analyzer.py</i>), each detected bounding box "
        "<i>b<sub>i</sub></i>=(<i>x<sub>1</sub>, y<sub>1</sub>, x<sub>2</sub>, y<sub>2</sub></i>) extracts the corresponding "
        "ROI from the integer label mask <b>M</b>. Matching class pixels yield mask area <i>A</i><sub>px,i</sub> and overlap ratio "
        "<i>A</i><sub>px,i</sub> / <i>A</i><sub>bbox,i</sub>. Physical area and equivalent circular diameter are derived "
        "<i>only</i> when image calibration <i>s</i> &gt; 0 (µm/px) is explicitly provided:",
        s_body0,
    ))
    story.append(eq_row(eq9, "9", 2.98, 0.36))
    story.append(Paragraph(
        "Whenever optical calibration is absent, physical columns remain strictly <i>null</i> in PostgreSQL/SQLite, render as "
        "“Uncalibrated” in UI tables, and carry an explicit calibration footnote inside PDF reports.",
        s_body0,
    ))

    story.append(Paragraph("H. Computational Complexity and Resolution Trade-Offs", s_h2))
    story.append(Paragraph(
        "Retaining the stride-4 (P2) grid increases intermediate activation memory by 4× relative to a stride-8 (P3) decoder "
        "at identical input dimensions. However, because our UIB encoder concentrates parameter growth in lower-resolution stages "
        "(C4: 160 ch, C5: 256 ch) while restricting C2 to 48 channels and projecting every FPN level to a compact <i>d<sub>fpn</sub></i>=128 "
        "width via 1×1 convolutions, the spatial cost remains practical on CPU or mid-range GPUs at 512×512 input resolution. "
        "Depthwise separable convolutions inside UIB blocks reduce multiply–accumulate operations (MACs) by roughly a factor of "
        "<i>k²</i> relative to dense <i>k×k</i> convolutions for equivalent receptive fields (k∈{3,5}), enabling thin-fibre "
        "preservation without prohibitive inference latency. Table IV-B compares memory scaling across candidate input sizes.",
        s_body0,
    ))
    story.append(tbl_block(
        "TABLE IV-B<br/>P2 FEATURE-MAP SPATIAL DIMENSIONS VS. INPUT RESOLUTION",
        [
            ("Input (H×W)", "P2 (H/4)", "P3 (H/8)", "P4 (H/16)", "P5 (H/32)", "Min. Fibre Res."),
            ("256 × 256", "64 × 64", "32 × 32", "16 × 16", "8 × 8", "Coarse"),
            ("512 × 512", "128 × 128", "64 × 64", "32 × 32", "16 × 16", "Balanced (Def.)"),
            ("640 × 640", "160 × 160", "80 × 80", "40 × 40", "20 × 20", "High Detail"),
            ("1024 × 1024", "256 × 256", "128 × 128", "64 × 64", "32 × 32", "Ultra-Fine"),
        ],
        [0.72 * inch, 0.56 * inch, 0.52 * inch, 0.52 * inch, 0.52 * inch, 0.66 * inch],
        center_cols=(1, 2, 3, 4, 5), header_center=True,
    ))

    # =======================================================================
    # SECTION V: CLASSICAL CV FALLBACK ENGINE
    # =======================================================================
    story.append(Paragraph("V. TRANSPARENT CLASSICAL CV FALLBACK ENGINE", s_h1))
    story.append(Paragraph("A. Operational Motivation and Honesty Contract", s_h2))
    story.append(Paragraph(
        "During local academic development on hardened Windows environments (e.g., Smart App Control / WDAC blocking compiled "
        "PyTorch native DLLs) or before field datasets finish annotation, researchers still need to upload real microscopic "
        "images and verify end-to-end storage, visualization, analytics, and reporting workflows. Rather than faking neural "
        "inference, we implement a genuine deterministic OpenCV morphometric engine (<i>backend/app/ml/classical_cv.py</i>) "
        "selectable via API parameter <i>engine</i> ∈ {auto, classical_cv, trained}. Every generated artifact and database record "
        "carries explicit <i>builtin:opencv-morphometrics</i> provenance and a visible <i>CLASSICAL CV — OpenCV</i> badge.",
        s_body0,
    ))

    story.append(Paragraph("B. Illumination Normalization and Adaptive Thresholding", s_h2))
    story.append(Paragraph(
        "Brightfield micrographs exhibit vignette darkening across filter corners, while darkfield and fluorescence captures "
        "invert particle polarity. The engine estimates a smooth background illumination field <i>B</i> via large-kernel Gaussian "
        "blur (kernel width ≈ 0.14·min(<i>H,W</i>), forced odd), infers brightfield polarity whenever median luminance exceeds "
        "110, computes absolute polarity-aligned difference, fuses normalized HSV saturation deviation (weight 0.85) to enhance "
        "colored synthetic fibres, and applies Otsu thresholding [9] bounded below by 0.72 × P<sub>88</sub> to suppress empty "
        "slides. Elliptical opening (3×3) and closing (5×5) remove isolated sensor speckles while bridging thin fibre gaps "
        "(Fig. 4).",
        s_body0,
    ))
    story.append(fig_block(fig4, "Fig. 4. Intermediate execution stages of the real OpenCV Classical CV Morphometric Engine running directly on DEMO-MIX-007_original.png: (a) input, (b) flat-field difference, (c) cleaned Otsu mask, (d) color-coded class mask, (e) annotated detection output.", 1.05))

    story.append(Paragraph("C. Geometric and Textural Shape Descriptors", s_h2))
    story.append(Paragraph(
        "For each extracted external contour with area in [max(90, 0.00028·HW), 0.45·HW], five interpretable features quantify "
        "morphology using exact bounding-box IoU, circularity, and solidity definitions:",
        s_body0,
    ))
    story.append(eq_row(eq10, "10", 3.10, 0.40))
    story.append(tbl_block(
        "TABLE V<br/>CLASSICAL CV MORPHOMETRIC DESCRIPTORS",
        [
            ("Descriptor", "Definition / Source", "Diagnostic Target"),
            ("Aspect Ratio (r_a)", "major / minor (minAreaRect)", "High (≥3.2) flags Fibres"),
            ("Circularity (γ)", "4πA / P² ∈ [0, 1]", "High (≥0.72) flags Spheres"),
            ("Solidity (σ)", "A / Area(convexHull)", "Separates beads vs. concave debris"),
            ("Texture Energy", "mean(|Laplacian(ROI)|)", "High (≥12.5) flags porous Foams"),
            ("Ring Contrast (ΔI)", "|mean(bg_ring) − mean(ROI)|", "Low (&lt;52) flags translucent Films"),
        ],
        [0.98 * inch, 1.32 * inch, 1.20 * inch],
        header_center=True,
    ))
    story.append(algo_box(
        "<b>Algorithm 1</b>  Deterministic Classical CV Contour Classification<br/>"
        "<b>Input:</b> contour <i>c</i>, grayscale image <i>G</i>, brightfield flag <i>f<sub>b</sub></i><br/>"
        "<b>Output:</b> category label ∈ {Sphere, Fragment, Fibre, Film, Foam}, score<br/>"
        "1: Compute <i>A</i>, <i>P</i>, γ = 4π<i>A</i>/<i>P</i>², hull solidity σ, aspect ratio <i>r<sub>a</sub></i><br/>"
        "2: Compute interior std <i>s</i><sub>in</sub>, Laplacian mean <i>e</i><sub>tex</sub>, ring contrast Δ<i>I</i><br/>"
        "3: <b>if</b> <i>r<sub>a</sub></i> ≥ 3.2 <b>or</b> (γ &lt; 0.24 <b>and</b> <i>A/P</i> &lt; 6.5) <b>then return</b> (Fibre, score)<br/>"
        "4: <b>else if</b> γ ≥ 0.72 <b>and</b> σ ≥ 0.86 <b>and</b> <i>r<sub>a</sub></i> ≤ 1.38 <b>then return</b> (Sphere, score)<br/>"
        "5: <b>else if</b> <i>e</i><sub>tex</sub> ≥ 12.5 <b>and</b> <i>s</i><sub>in</sub> ≥ 22.0 <b>and</b> <i>A</i> ≥ 450 <b>then return</b> (Foam, score)<br/>"
        "6: <b>else if</b> Δ<i>I</i> &lt; 52.0 <b>and</b> <i>A</i> ≥ 600 <b>and</b> σ ≥ 0.65 <b>then return</b> (Film, score)<br/>"
        "7: <b>else return</b> (Fragment, score)"
    ))
    story.append(Paragraph(
        "Notice that scores emitted by Algorithm 1 are explicitly documented as <i>heuristic morphological shape scores</i> rather "
        "than calibrated neural-network posterior probabilities.",
        s_body0,
    ))

    # =======================================================================
    # SECTION VI: EVALUATION PROTOCOL & ABLATION PLAN
    # =======================================================================
    story.append(Paragraph("VI. EVALUATION PROTOCOL AND ABLATION DESIGN", s_h1))
    story.append(Paragraph("A. Object Detection Metrics", s_h2))
    story.append(Paragraph(
        "Given ground-truth bounding boxes and confidence-sorted predictions matched greedily at IoU threshold τ (Eq. 10), "
        "the evaluator (<i>backend/app/ml/evaluation/evaluator.py</i>) counts true positives (TP), false positives (FP), and false "
        "negatives (FN) to compute Precision (TP/(TP+FP)), Recall (TP/(TP+FN)), harmonic F1 score, a (5+1)×(5+1) confusion matrix "
        "(including background false positives/negatives), 11-point interpolated per-class AP@0.5, and COCO-style multi-threshold "
        "mAP@0.5:0.95:",
        s_body0,
    ))
    story.append(eq_row(eq11, "11", 3.05, 0.40))

    story.append(Paragraph("B. Semantic Segmentation and Boundary Metrics", s_h2))
    story.append(Paragraph(
        "For pixel-level segmentation masks across foreground classes <i>c</i> ∈ {1,…,5}, the evaluator computes per-class IoU, "
        "mean IoU (mIoU), Dice coefficient, and a tolerance-relaxed Boundary F1 score (BF<sub>1</sub>) [8] using a 2-pixel "
        "elliptical dilation structuring element <i>D<sub>t</sub></i>(·):",
        s_body0,
    ))
    story.append(eq_row(eq12, "12", 3.22, 0.42))

    story.append(Paragraph("C. Strict NOT EVALUATED Gating Policy", s_h2))
    story.append(Paragraph(
        "Whenever ground-truth boxes or segmentation masks are absent for an image or validation dataset, every backend endpoint, "
        "dashboard card, evaluation table, and generated PDF report strictly emits <i>NOT EVALUATED</i> with <i>null</i> numeric "
        "fields. This design prevents accidental publication of hallucinated or demo-derived performance claims.",
        s_body0,
    ))

    story.append(Paragraph("D. Proposed Ablation Study Matrix", s_h2))
    story.append(Paragraph(
        "Once annotated multi-laboratory datasets are curated, Table VI prescribes a controlled five-variant ablation protocol "
        "isolating the individual contribution of each architectural enhancement proposed in Section IV.",
        s_body0,
    ))
    story.append(tbl_block(
        "TABLE VI<br/>PROPOSED ABLATION STUDY PROTOCOL (POST-TRAINING)",
        [
            ("Variant", "P2 Stage", "Boundary Head", "Class-Aware Aug.", "Primary Metric Target"),
            ("A0 (Baseline)", "No (P3–P5)", "No", "No", "Baseline mIoU / BF1"),
            ("A1 (+P2)", "Yes (P2–P5)", "No", "No", "Small Sphere / Fibre gain"),
            ("A2 (+Bnd.)", "Yes (P2–P5)", "Yes (λ_b=0.5)", "No", "Edge sharpness (BF1)"),
            ("A3 (+Aug.)", "Yes (P2–P5)", "Yes (λ_b=0.5)", "Yes", "Rare-class IoU balance"),
            ("A4 (Full+YOLO)", "Yes + YOLO", "Yes (λ_b=0.5)", "Yes", "Joint count + area error"),
        ],
        [0.74 * inch, 0.62 * inch, 0.68 * inch, 0.68 * inch, 0.78 * inch],
        center_cols=(1, 2, 3), header_center=True,
    ))

    # =======================================================================
    # SECTION VII: FULL-STACK PLATFORM & DATABASE DESIGN
    # =======================================================================
    story.append(Paragraph("VII. FULL-STACK ARCHITECTURE AND DATABASE DESIGN", s_h1))
    story.append(Paragraph(
        "Research-grade software must guarantee relational integrity, traceability, and reproducible storage beyond isolated "
        "inference scripts. Table VII enumerates the 18 normalized SQLAlchemy 2.0 ORM tables managed by Alembic migrations "
        "(revision <i>9648d61a66c3_initial_schema.py</i>), illustrated conceptually in Fig. 8.",
        s_body0,
    ))
    story.append(fig_block(fig8, "Fig. 8. Simplified entity-relationship overview across the 18 normalized relational ORM tables enforcing laboratory scoping, soft deletion, and strict separation between live inference tables and Quick Demo records.", 1.98))

    story.append(tbl_block(
        "TABLE VII<br/>RELATIONAL DATABASE SCHEMA DICTIONARY (18 DOMAIN TABLES)",
        [
            ("Table Name", "Primary Role &amp; Key Foreign Keys", "Soft Del."),
            ("roles", "5 RBAC role definitions (unique name, display)", "No"),
            ("permissions", "27 granular action codes (e.g., images:upload)", "No"),
            ("role_permissions", "M:N association (role_id, permission_id)", "No"),
            ("laboratories", "Isolated research labs (code, institution)", "Yes"),
            ("users", "Accounts (bcrypt hash, role_id, lab_id)", "Yes"),
            ("research_projects", "Campaigns (owner_id, lab_id, matrix, status)", "Yes"),
            ("samples", "Field samples (project_id, GPS, pore size)", "Yes"),
            ("microscopic_images", "Captures (sample_id, dims, scale_um_per_px)", "Yes"),
            ("model_configurations", "Swappable YOLO/MNv4 weight paths &amp; params", "Yes"),
            ("analysis_jobs", "Async job tracking (mode, progress, logs)", "Yes"),
            ("detection_results", "Job-level box summary (job_id, class counts)", "Yes"),
            ("detected_particles", "Per-particle boxes, mask px, µm², eq. Ø", "No"),
            ("segmentation_results", "Mask paths, pixel counts, fg ratio", "Yes"),
            ("analysis_metrics", "GT evaluation metrics (or NOT_EVALUATED)", "No"),
            ("demo_datasets", "12 seeded synthetic demo samples (DEMO)", "Yes"),
            ("demo_results", "Executed demo runs (isolated from live)", "Yes"),
            ("reports", "Generated PDF/CSV archive &amp; data_mode", "Yes"),
            ("audit_logs", "Immutable security/CRUD activity trail", "No"),
        ],
        [1.14 * inch, 1.92 * inch, 0.44 * inch],
        center_cols=(2,), header_center=True,
    ))

    story.append(Paragraph("A. Portability, Indexing, and Soft-Delete Strategy", s_h2))
    story.append(Paragraph(
        "All ORM columns employ portable SQLAlchemy 2.0 types (<i>Integer, String, Text, Boolean, Float, Date, DateTime(tz), "
        "JSON</i>), enabling identical schema generation on PostgreSQL 16 (production Docker deployment with connection pooling, "
        "<i>pool_size=10, max_overflow=20</i>) and SQLite with WAL journaling and enforced foreign keys "
        "(<i>PRAGMA foreign_keys=ON</i>) for zero-setup local verification. Batch-mode Alembic migrations ensure reversible "
        "schema upgrades on both engines. B-tree indexes cover primary lookup codes (<i>project_code, sample_code, image_code, "
        "job_code, report_code</i>), foreign keys (<i>laboratory_id, project_id, sample_id, job_id</i>), workflow status flags "
        "(<i>status, is_active, is_deleted</i>), and UTC creation timestamps (<i>created_at</i>) for fast paginated filtering "
        "and time-series dashboard aggregation.",
        s_body0,
    ))
    story.append(Paragraph(
        "Destructive deletions across projects, samples, images, users, analyses, reports, and demo records execute soft "
        "deletion (<i>is_deleted=True, deleted_at=UTC_now</i>) rather than physical row removal. This preserves referential "
        "integrity across historical audit logs and enables administrative recovery while keeping active REST queries strictly "
        "filtered to non-deleted entities.",
        s_body,
    ))

    # =======================================================================
    # SECTION VIII: SECURITY, AUTH, AND RBAC
    # =======================================================================
    story.append(Paragraph("VIII. SECURITY, AUTHENTICATION, AND RBAC", s_h1))
    story.append(Paragraph("A. Password Hashing and JWT Token Lifecycle", s_h2))
    story.append(Paragraph(
        "User passwords are salted and hashed directly via <i>bcrypt</i> (cost factor 12), avoiding legacy wrapper "
        "incompatibilities. Authentication issues paired HS256 JWT tokens: short-lived access tokens (60 min TTL embedding "
        "<i>sub, role, laboratory_id, type=access</i>) and refresh tokens (7 d TTL, <i>type=refresh</i>). The Axios HTTP client "
        "transparently queues concurrent 401 requests during silent token refresh and clears local session storage on refresh "
        "failure. Public self-registration defaults strictly to the read-only <i>VIEWER</i> role to prevent privilege escalation "
        "(Fig. 11).",
        s_body0,
    ))
    story.append(fig_block(fig11, "Fig. 11. End-to-end authentication, silent JWT refresh queueing, dual permission/laboratory authorization, and immutable audit logging flow.", 1.25))

    story.append(Paragraph("B. Five-Role Permission Matrix", s_h2))
    story.append(Paragraph(
        "Every protected REST endpoint validates both permission grants (<i>require_permission</i>) and resource scoping "
        "(<i>check_project_access</i>) before touching database records (Algorithm 2, Table VIII).",
        s_body0,
    ))
    story.append(tbl_block(
        "TABLE VIII<br/>FIVE-ROLE ACCESS CONTROL PERMISSION MATRIX (27 CODES)",
        [
            ("Module / Action", "SA", "LA", "RE", "LT", "VW"),
            ("users:read / write", "✓", "✓*", "—", "—", "—"),
            ("users:delete", "✓", "—", "—", "—", "—"),
            ("labs:read / write", "✓", "R", "R", "R", "R"),
            ("projects:read / write / delete", "✓", "✓*", "✓†", "R", "R"),
            ("samples:read / write", "✓", "✓*", "✓", "✓*", "R"),
            ("samples:delete", "✓", "✓*", "—", "—", "—"),
            ("images:read / upload", "✓", "✓*", "✓", "✓", "R"),
            ("images:delete", "✓", "✓*", "✓†", "—", "—"),
            ("analysis:read / run", "✓", "✓", "✓", "✓", "R"),
            ("analysis:delete", "✓", "✓*", "—", "—", "—"),
            ("models:read / write", "✓", "R", "R", "—", "R"),
            ("demo:read / manage", "✓", "R", "R", "R", "R"),
            ("reports:read / generate", "✓", "✓", "✓", "✓", "R"),
            ("reports:delete", "✓", "✓*", "—", "—", "—"),
            ("analytics:read", "✓", "✓", "✓", "✓", "✓"),
            ("audit:read / settings:manage", "✓", "—", "—", "—", "—"),
        ],
        [1.65 * inch, 0.37 * inch, 0.37 * inch, 0.37 * inch, 0.37 * inch, 0.37 * inch],
        center_cols=(1, 2, 3, 4, 5), header_center=True,
        footnote="SA=Super Admin, LA=Lab Admin, RE=Researcher, LT=Lab Tech, VW=Viewer; R=read-only, *=lab-scoped, †=owner-scoped.",
    ))
    story.append(algo_box(
        "<b>Algorithm 2</b>  Laboratory &amp; Ownership Authorization Guard<br/>"
        "<b>Input:</b> user <i>u</i>, owner_id <i>o</i>, resource lab_id <i>l</i>, owner_req flag<br/>"
        "1: <b>if</b> u.role = SUPER_ADMIN <b>then return ALLOW</b><br/>"
        "2: <b>if</b> u.lab_id ≠ null <b>and</b> <i>l</i> ≠ null <b>and</b> u.lab_id ≠ <i>l</i> <b>then</b><br/>"
        "3: &nbsp;&nbsp;&nbsp;<b>raise</b> HTTP 403 (“Belongs to another laboratory”)<br/>"
        "4: <b>if</b> u.role = LABORATORY_ADMIN <b>then return ALLOW</b><br/>"
        "5: <b>if</b> owner_req <b>and</b> <i>o</i> ≠ null <b>and</b> <i>o</i> ≠ u.id <b>then</b><br/>"
        "6: &nbsp;&nbsp;&nbsp;<b>raise</b> HTTP 403 (“Resource ownership required”)<br/>"
        "7: <b>return ALLOW</b>"
    ))

    # =======================================================================
    # SECTION IX: REST API, ASYNC JOBS, AND FRONTEND
    # =======================================================================
    story.append(Paragraph("IX. REST API, ASYNC JOBS, AND FRONTEND DESIGN", s_h1))
    story.append(Paragraph("A. Complete REST &amp; WebSocket API Surface", s_h2))
    story.append(Paragraph(
        "All backend endpoints are automatically documented via OpenAPI / Swagger UI (<i>/docs</i>) with Pydantic v2 validation "
        "and paginated list envelopes (<i>items, total, page, page_size, total_pages</i>). Table IX summarizes the API groups.",
        s_body0,
    ))
    story.append(tbl_block(
        "TABLE IX<br/>REST AND WEBSOCKET API ENDPOINT CATALOG",
        [
            ("Route Group", "Methods &amp; Key Endpoints", "Auth / Perm."),
            ("Auth", "POST /login, /register, /refresh, /logout, /forgot-password; GET /me", "Public / JWT"),
            ("Users &amp; Labs", "CRUD /users, /laboratories; GET /roles", "users:*, labs:*"),
            ("Projects", "GET, POST /projects; GET, PUT, DELETE /projects/{id}", "projects:*"),
            ("Samples", "GET, POST /samples; GET, PUT, DELETE /samples/{id}", "samples:*"),
            ("Images", "POST /images/upload; GET, PUT, DELETE /images/{id}; GET /file", "images:*"),
            ("AI Analysis", "POST /detect, /segment, /combined; GET /history, /models/status, /{id}/file/{kind}", "analysis:*"),
            ("Quick Demo", "GET /datasets, /samples, /results; POST /run, /reset; GET /asset/{kind}", "demo:*"),
            ("Models/Eval", "CRUD /models; GET /evaluation", "models:*"),
            ("Analytics", "GET /dashboard, /distribution, /trends (filters + mode)", "analytics:read"),
            ("Reports", "POST /generate; GET /reports, /{id}/download; DELETE /{id}", "reports:*"),
            ("Audit", "GET /audit-logs (search, action, status, pagination)", "audit:read"),
            ("Realtime WS", "WS /ws/jobs/{job_id} (streams progress &amp; state)", "Job polling"),
        ],
        [0.72 * inch, 2.02 * inch, 0.76 * inch],
        header_center=True,
    ))

    story.append(Paragraph("B. Asynchronous Background Job Architecture", s_h2))
    story.append(Paragraph(
        "Large high-resolution microscopy TIFF captures can require seconds of preprocessing and inference. Jobs are persisted "
        "immediately in <i>analysis_jobs</i> and dispatched via Celery + Redis when <i>USE_CELERY=true</i>, falling back "
        "automatically to an in-process <i>ThreadPoolExecutor</i> (2 workers) in single-node deployments (Fig. 9). Timestamped "
        "execution logs and progress percentages (0→10→30→65→100%) are streamed over WebSockets and polled cleanly from "
        "<b>Analysis History</b>.",
        s_body0,
    ))
    story.append(fig_block(fig9, "Fig. 9. Background analysis job state machine highlighting honest terminal states (completed, model_not_configured, failed) and WebSocket progress updates.", 0.98))

    story.append(Paragraph("C. Scientific Frontend Architecture", s_h2))
    story.append(Paragraph(
        "The React 18 / TypeScript frontend organizes 14 role-filtered sidebar views inside a deep-navy (<i>#0B1E3B</i>) and "
        "slate-50 laboratory shell with teal (<i>#0D9488</i>) and emerald accents: <i>Dashboard, Research Projects, Laboratory "
        "Samples, Image Upload, Object Detection, Semantic Segmentation, Combined Analysis, Analysis History, AI Model Evaluation, "
        "Analytics, Reports, User Management, Settings</i>, and <i>Audit Logs</i>, plus Login, Register, Forgot Password, and "
        "Profile pages.",
        s_body0,
    ))
    story.append(Paragraph(
        "A persistent header mode switcher toggles explicitly between <b>LIVE AI ANALYSIS</b> (teal) and <b>QUICK DEMO</b> "
        "(amber). A contextual banner remains pinned beneath the header on every screen so users can never confuse precomputed "
        "demonstration outputs with live image analysis. On segmentation and combined views, an interactive opacity slider blends "
        "the color-coded mask directly over the original microscopic capture in real time using CSS compositing.",
        s_body,
    ))

    # =======================================================================
    # SECTION X: SCIENTIFIC REPORTING & DEMO VISUALS
    # =======================================================================
    story.append(Paragraph("X. VISUALIZATION AND SCIENTIFIC REPORTING", s_h1))
    story.append(Paragraph("A. Multi-Panel Quick Demo Presentation Outputs", s_h2))
    story.append(Paragraph(
        "Figs. 5 and 6 showcase genuine assets generated by the deterministic Quick Demo generator (<i>DEMO-MIX-007</i> and six "
        "dominant-morphology samples). Each sample renders the exact six-class color legend, calibrated scale bar, confidence "
        "label, and unmistakable top <i>DEMO DATA</i> banner.",
        s_body0,
    ))
    story.append(fig_block(fig5, "Fig. 5. Four-panel Quick Demo comparison view (DEMO-MIX-007, DEMO DATA): (a) original brightfield image, (b) precomputed bounding boxes, (c) color-coded 6-class semantic mask, and (d) combined overlay.", 2.75))
    story.append(fig_block(fig6, "Fig. 6. Representative Quick Demo morphological gallery Part I: Spheres, Fragments, Fibres, Films, Foams, and Mixed Harbour distributions (all synthetic DEMO DATA).", 2.08))
    story.append(fig_block(fig6b, "Fig. 13. Quick Demo morphological gallery Part II: Urban Runoff, High-Mag Fibres, Weathered Sand Debris, Calibrated Microbeads, Agricultural Soil Films/Fibres, and Balanced 5-Class scenarios (DEMO DATA).", 2.08))

    story.append(Paragraph("B. Automated ReportLab PDF and CSV Export Engine", s_h2))
    story.append(Paragraph(
        "Researchers generate archival reports via <i>POST /api/reports/generate</i>. PDF reports compiled with ReportLab "
        "(<i>report_generator.py</i>) embed: (1) a navy header banner with UTC timestamp, (2) a high-visibility color-coded "
        "data-source banner (amber for <i>DEMO DATA</i>, teal for <i>LIVE AI ANALYSIS</i>), (3) structured project/sample/"
        "magnification/calibration metadata, (4) a 2×2 visual comparison grid (original, detection, mask, combined overlay), "
        "(5) embedded Matplotlib bar and pie distribution charts, (6) category share and pixel/physical area summary tables, "
        "(7) per-particle bounding-box and confidence tables, and (8) model architecture and evaluation status (explicitly "
        "noting <i>NOT_EVALUATED</i> when ground truth is absent). Structured CSV exports carry a mandatory <i>data_source</i> "
        "column on every row to prevent spreadsheet misattribution.",
        s_body0,
    ))
    story.append(tbl_block(
        "TABLE IX-B<br/>SCIENTIFIC REPORT PDF &amp; CSV REPRODUCIBILITY CHECKLIST",
        [
            ("Section / Field", "PDF Report", "CSV Export", "Integrity Rule"),
            ("Mode Watermark", "Amber/Teal Banner", "data_source col.", "Explicit LIVE vs. DEMO"),
            ("Sample Metadata", "Code, Mag., Lab, Date", "report_title col.", "Matches DB record"),
            ("Scale Calibration", "µm/px or Uncalibrated", "Blank if uncal.", "No assumed µm²"),
            ("Visual Artifacts", "2×2 Image Grid", "N/A (tabular)", "Orig/Det/Mask/Comb"),
            ("Category Stats", "Bar + Pie + Table", "Aggregated rows", "Canonical 5 classes"),
            ("Particle Table", "Top 40 boxes + conf.", "All particles", "Pixel &amp; eq. Ø"),
            ("Model &amp; Eval", "Name, ver., NOT_EVAL.", "N/A", "No invented accuracy"),
        ],
        [0.92 * inch, 0.90 * inch, 0.78 * inch, 0.90 * inch],
        header_center=True,
    ))

    # =======================================================================
    # SECTION XI: DEPLOYMENT & VERIFICATION RESULTS
    # =======================================================================
    story.append(Paragraph("XI. DEPLOYMENT AND VERIFICATION RESULTS", s_h1))
    story.append(Paragraph("A. Containerized Linux Deployment Topology", s_h2))
    story.append(Paragraph(
        "For production and full PyTorch/YOLO execution without host OS DLL restrictions, <i>docker-compose.yml</i> orchestrates "
        "five coordinated services: <i>postgres:16-alpine</i>, <i>redis:7-alpine</i>, FastAPI <i>backend</i>, Celery "
        "<i>worker</i>, and Nginx <i>frontend</i> reverse proxy (Fig. 10). Shared bind mounts persist <i>./storage</i>, "
        "<i>./datasets</i>, and <i>./ml_models</i> outside container lifecycles so trained weights can be updated without "
        "rebuilding images. For local Windows evaluation, double-click scripts (<i>start_quick_demo.bat</i>, "
        "<i>stop_app.bat</i>) launch FastAPI on port <i>8008</i> and Vite on port <i>5178</i> after checking dependencies and "
        "running Alembic migrations.",
        s_body0,
    ))
    story.append(fig_block(fig10, "Fig. 10. Five-service Docker Compose production deployment topology providing PostgreSQL persistence, Redis-backed Celery workers, Nginx reverse proxying, and isolated Linux PyTorch execution.", 1.15))

    story.append(Paragraph("B. Honest Deep-Learning Benchmark Status", s_h2))
    story.append(Paragraph(
        "Table X explicitly records the evaluation status of neural-network metrics. Because annotated multi-laboratory "
        "microplastic training datasets and trained checkpoints (<i>best.pt</i>, <i>mnv4_conv_m_fpn_best.pth</i>) have not yet "
        "been supplied, every neural metric is faithfully marked <i>NOT EVALUATED</i>.",
        s_body0,
    ))
    story.append(tbl_block(
        "TABLE X<br/>DEEP-LEARNING BENCHMARK STATUS (NO FABRICATED METRICS)",
        [
            ("Module", "Evaluation Metric", "Value", "Status"),
            ("YOLO Detector", "Precision / Recall / F1", "TBD", "NOT EVALUATED"),
            ("YOLO Detector", "mAP@0.5", "TBD", "NOT EVALUATED"),
            ("YOLO Detector", "mAP@0.5:0.95", "TBD", "NOT EVALUATED"),
            ("MNv4-Conv-M-FPN", "Mean IoU (mIoU)", "TBD", "NOT EVALUATED"),
            ("MNv4-Conv-M-FPN", "Dice Coefficient", "TBD", "NOT EVALUATED"),
            ("MNv4-Conv-M-FPN", "Boundary F1 (2 px tol.)", "TBD", "NOT EVALUATED"),
        ],
        [1.00 * inch, 1.16 * inch, 0.44 * inch, 0.90 * inch],
        center_cols=(2, 3), header_center=True,
    ))

    story.append(Paragraph("C. Automated End-to-End Verification Matrix", s_h2))
    story.append(Paragraph(
        "All non-GPU software, database, authorization, vision-fallback, demo-isolation, reporting, and mathematical evaluation "
        "subsystems were verified automatically via <i>pytest tests/test_api_e2e.py -v</i> (6/6 passed in 16.36 s) and "
        "production TypeScript/Vite compilation (<i>tsc &amp;&amp; vite build</i>, 2,079 modules in 4.96 s, zero errors). "
        "Table XI records every verified assertion.",
        s_body0,
    ))
    story.append(tbl_block(
        "TABLE XI<br/>VERIFIED SOFTWARE, SECURITY, AND PIPELINE TEST RESULTS",
        [
            ("Test Suite / Check", "Verified Assertion &amp; Observed Outcome", "Result"),
            ("Alembic Migration", "Initial schema created 18 tables + alembic_version", "PASS"),
            ("Auth &amp; Session", "401 on bad password/unauth; 200 login + /auth/me", "PASS"),
            ("5-Role RBAC", "Viewer/Tech/Res/LabAdmin blocked with HTTP 403", "PASS"),
            ("Projects/Samples CRUD", "Create, update, soft-delete persisted in DB", "PASS"),
            ("Image Upload &amp; Serve", "Multipart PNG stored, valid %PNG bytes served", "PASS"),
            ("Trained-Only Honesty", "engine=trained → model_not_configured, 0 boxes", "PASS"),
            ("OpenCV CV Fallback", "engine=auto → ≥2 particles, valid det/mask/comb PNG", "PASS"),
            ("Quick Demo Isolation", "12 samples (60 PNGs) all tagged DEMO DATA", "PASS"),
            ("ReportLab PDF Export", "POST /reports/generate → valid %PDF- binary stream", "PASS"),
            ("CSV Export Labeling", "Downloaded CSV contains DEMO DATA source column", "PASS"),
            ("Analytics API Modes", "Live vs Demo separated; seg. accuracy NOT_EVAL.", "PASS"),
            ("Evaluator Unit Math", "Det. F1=1.0; Seg. mIoU ∈ [0.80,0.85]; None→NOT_EVAL.", "PASS"),
            ("Frontend Prod. Build", "tsc + vite build: 2,079 modules, 4.96 s, 0 errors", "PASS"),
        ],
        [0.98 * inch, 2.12 * inch, 0.40 * inch],
        center_cols=(2,), header_center=True,
    ))

    story.append(Paragraph("D. Host Environment Diagnostic Case Study", s_h2))
    story.append(Paragraph(
        "During local verification on Windows 11, installing <i>torch==2.16.0+cpu</i>, <i>torchvision==0.29.2+cpu</i>, and "
        "<i>ultralytics==8.4.262</i> succeeded cleanly; however, Windows Application Control policy blocked loading PyTorch’s "
        "compiled native extension (<i>DLL load failed while importing _C</i>). A subtle secondary bug was also identified and "
        "fixed: repeated calls to <i>import torch</i> after an initial failure mask the root OS policy message with “<i>torch "
        "can only be initialized once per process</i>.” Caching the initial import result inside <i>segmenter.py</i> preserves "
        "the exact diagnostic error across subsequent health probes. This real-world finding empirically reinforces both the "
        "Dockerized Linux deployment and the non-blocking OpenCV fallback engine.",
        s_body0,
    ))

    # =======================================================================
    # SECTION XII: DISCUSSION, LIMITATIONS & FUTURE WORK
    # =======================================================================
    story.append(Paragraph("XII. DISCUSSION, LIMITATIONS, AND FUTURE WORK", s_h1))
    story.append(Paragraph(
        "<b>Strengths of Integrated Platform Design.</b> Treating the AI model, database governance, calibration math, and "
        "reporting pipeline as a single co-designed artifact prevents common translational failures—most notably accidental "
        "mixing of demo samples with laboratory records, uncalibrated conversion of pixels to micrometers, and silent omission "
        "of audit trails. In particular, decoupling model weight paths inside <i>model_configurations</i> enables laboratories to "
        "upgrade detector or segmenter checkpoints seamlessly as new regional datasets become available.",
        s_body0,
    ))
    story.append(Paragraph("<b>Key Limitations.</b> Four concrete limitations warrant careful attention:", s_body))
    for l in [
        "1) <b>Pending Empirical Deep-Learning Training:</b> Until multi-laboratory annotated bounding-box and pixel-level segmentation datasets are trained using <i>train_yolo.py</i> and <i>train_mnv4_fpn.py</i>, empirical neural performance (Table X) and the ablation study (Table VI) remain unpopulated.",
        "2) <b>Classical CV Generalization Bounds:</b> While OpenCV morphometrics genuinely process real micrographs without neural weights, rule-based thresholds degrade under severe particle overlap, low-contrast translucent biofilms, dark filter debris, and non-uniform fiber tangles.",
        "3) <b>Single-Modality Visual Ambiguity:</b> Optical morphology cannot definitively confirm synthetic polymer chemistry (e.g., differentiating polyethylene, polypropylene, PET, or polyamide from natural cellulose/chitin). False positives in organic-rich samples remain a recognized risk [12].",
        "4) <b>Single-Node SQLite Concurrency:</b> Local fallback uses SQLite WAL mode for zero-setup convenience; multi-user concurrent laboratory deployments should run PostgreSQL 16 + Celery/Redis via the supplied Docker Compose stack.",
    ]:
        story.append(Paragraph(l, s_bul))

    story.append(Paragraph("<b>Future Research Directions.</b> Promising extensions include:", s_body))
    for f in [
        "• <b>Active Learning Annotation Loop:</b> Integrating human-in-the-loop polygon corrections directly inside the viewer to bootstrap training masks from verified Classical CV proposals, dramatically reducing annotation cost.",
        "• <b>Instance-Aware Thin Fibre Separation:</b> Extending semantic masks with affinity fields or skeleton-tracking decoders to split crossing fibres during automated length measurement.",
        "• <b>Multimodal Spectroscopic Fusion:</b> Pairing microscopy records with µ-FTIR or Raman peak spectra inside the relational schema to yield simultaneous morphological and polymer-composition reports.",
        "• <b>ONNX / TensorRT Quantization:</b> Exporting trained MNv4-Conv-M-FPN checkpoints to INT8/FP16 ONNX Runtime for edge deployment on embedded microscope cameras.",
    ]:
        story.append(Paragraph(f, s_bul))

    # =======================================================================
    # SECTION XIII: CONCLUSION
    # =======================================================================
    story.append(Paragraph("XIII. CONCLUSION", s_h1))
    story.append(Paragraph(
        "This paper presented a complete, scientifically honest framework for automated microplastic object detection, "
        "multi-scale boundary-aware semantic segmentation, and full-stack laboratory data management. By combining a modular "
        "Ultralytics YOLO detector, a native PyTorch <i>MNv4-Conv-M-FPN</i> segmentation network featuring high-resolution "
        "P2 fusion and boundary-attention supervision, a composite CE + Dice + Boundary BCE loss, class-aware lossless "
        "augmentation, a transparent OpenCV Classical CV fallback engine, calibration-safe morphometrics, 18 normalized database "
        "tables, five-role RBAC governance, segregated Quick Demo presentation assets, and automated ReportLab PDF/CSV reporting, "
        "the framework delivers an end-to-end foundation ready for both academic defense and rigorous empirical training.",
        s_body0,
    ))

    # =======================================================================
    # APPENDIX A: CONFIGURATION & APPENDIX B: DEMO CATALOG
    # =======================================================================
    story.append(tbl_block(
        "TABLE XII<br/>PRIMARY DEPLOYMENT &amp; MODEL CONFIGURATION PARAMETERS",
        [
            ("Variable", "Default / Role"),
            ("DATABASE_URL", "PostgreSQL URI (prod) or SQLite fallback"),
            ("SECRET_KEY / JWT_ALG", "HS256 signing key (60m access, 7d refresh)"),
            ("YOLO_MODEL_PATH", "ml_models/detection/best.pt"),
            ("SEGMENTATION_<br/>MODEL_PATH", "ml_models/segmentation/<br/>mnv4_conv_m_fpn_best.pth"),
            ("DEFAULT_CONF / IOU", "0.25 confidence / 0.45 NMS IoU"),
            ("USE_CELERY", "true (Redis worker) or false (ThreadPool)"),
            ("MAX_UPLOAD_SIZE_MB", "50 MB per microscopic image"),
            ("CORS_ORIGINS", "Allowed frontend origins (:5178, :3000)"),
            ("SEED_DEFAULT_DATA", "Seeds 5 roles, 2 labs, 12 demo samples"),
        ],
        [1.48 * inch, 2.02 * inch],
        header_center=True,
        section_heading="APPENDIX A<br/>KEY ENVIRONMENT CONFIGURATION VARIABLES",
    ))

    demo_rows = [("Code", "Focus", "Mag.", "Scale (µm/px)", "Sph/Frg/Fib/Flm/Fom")]
    for sp in DEMO_SPECS:
        p = sp["particles"]
        counts = f"{p['Sphere']}/{p['Fragment']}/{p['Fibre']}/{p['Film']}/{p['Foam']}"
        demo_rows.append((sp["sample_code"], sp["category_focus"], sp["magnification"], f"{sp['scale_um_per_px']:.2f}", counts))
    story.append(tbl_block(
        "TABLE XIII<br/>ALL 12 PRECOMPUTED SYNTHETIC MICROSCOPY DEMO SCENARIOS",
        demo_rows,
        [0.86 * inch, 0.56 * inch, 0.36 * inch, 0.62 * inch, 1.10 * inch],
        center_cols=(1, 2, 3, 4), header_center=True,
        section_heading="APPENDIX B<br/>COMPLETE QUICK DEMO SAMPLE CATALOG (DEMO DATA)",
    ))

    story.append(Paragraph("APPENDIX C<br/>LIVE MODEL TRAINING &amp; WEIGHT DEPLOYMENT PROTOCOL", s_h1))
    story.append(Paragraph(
        "To transition from Quick Demo or Classical CV fallback to full deep-learning inference on a Linux/GPU workstation or "
        "Docker container, researchers execute the two bundled training scripts against paired annotated datasets:",
        s_body0,
    ))
    story.append(algo_box(
        "<b>1. Train 5-Class YOLO Object Detector:</b><br/>"
        "<font face='Courier' size='6.4'>python backend/app/ml/detection/train_yolo.py \\<br/>"
        "&nbsp;&nbsp;--data datasets/microplastics_yolo.yaml \\<br/>"
        "&nbsp;&nbsp;--epochs 100 --imgsz 640 --batch 16<br/>"
        "# Output: ml_models/detection/best.pt</font><br/><br/>"
        "<b>2. Train MNv4-Conv-M-FPN (P2 + Boundary-Aware):</b><br/>"
        "<font face='Courier' size='6.4'>python backend/app/ml/segmentation/train_mnv4_fpn.py \\<br/>"
        "&nbsp;&nbsp;--train-dir datasets/training \\<br/>"
        "&nbsp;&nbsp;--val-dir datasets/validation \\<br/>"
        "&nbsp;&nbsp;--epochs 50 --img-size 512 --batch-size 4<br/>"
        "# Output: ml_models/segmentation/mnv4_conv_m_fpn_best.pth</font>"
    ))
    story.append(Paragraph(
        "Once both checkpoints are placed inside <i>ml_models/</i> (or custom paths are saved via <b>Settings → AI Model "
        "Configurations</b>), the backend health probe <i>GET /api/analysis/models/status</i> automatically flips "
        "<i>live_ready</i> to <i>true</i> with zero frontend code changes. Subsequent runs with ground-truth annotations "
        "populate the genuine evaluation metrics specified in Table X.",
        s_body0,
    ))

    story.append(Paragraph("APPENDIX D<br/>FRONTEND MODULE &amp; PERMISSION ARCHITECTURE", s_h1))
    story.append(Paragraph(
        "Table XIV documents all 14 role-filtered sidebar routes inside the React 18 / TypeScript web application alongside "
        "their guarding RBAC permission code and primary backend REST endpoint prefix.",
        s_body0,
    ))
    story.append(tbl_block(
        "TABLE XIV<br/>COMPLETE 14-MODULE FRONTEND NAVIGATION &amp; API MAPPING",
        [
            ("Route", "Sidebar Module", "Permission", "Primary API"),
            ("/", "Dashboard", "analytics:read", "/api/analytics/dashboard"),
            ("/projects", "Research Projects", "projects:read", "/api/projects"),
            ("/samples", "Laboratory Samples", "samples:read", "/api/samples"),
            ("/upload", "Image Upload", "images:upload", "/api/images/upload"),
            ("/detection", "Object Detection", "analysis:read", "/api/analysis/detect"),
            ("/segmentation", "Semantic Seg.", "analysis:read", "/api/analysis/segment"),
            ("/combined", "Combined Analysis", "analysis:read", "/api/analysis/combined"),
            ("/history", "Analysis History", "analysis:read", "/api/analysis/history"),
            ("/evaluation", "Model Evaluation", "models:read", "/api/evaluation"),
            ("/analytics", "Analytics", "analytics:read", "/api/analytics/*"),
            ("/reports", "Reports", "reports:read", "/api/reports/*"),
            ("/users", "User Management", "users:read", "/api/users, /laboratories"),
            ("/settings", "Settings", "models:read", "/api/models, /demo/*"),
            ("/audit-logs", "Audit Logs", "audit:read", "/api/audit-logs"),
        ],
        [0.72 * inch, 0.94 * inch, 0.78 * inch, 1.06 * inch],
        header_center=True,
    ))

    story.append(tbl_block(
        "TABLE XV<br/>KEY REPOSITORY MODULES AND ENGINEERING RESPONSIBILITIES",
        [
            ("Path / Module", "Responsibility"),
            ("backend/app/core/", "Pydantic settings, bcrypt/JWT security, constants, RBAC deps"),
            ("backend/app/models/", "18 normalized SQLAlchemy 2.0 ORM tables + mixins"),
            ("backend/alembic/", "Reversible schema migration environment &amp; initial rev."),
            ("backend/app/ml/detection/", "Ultralytics YOLO adapter + 5-class training script"),
            ("backend/app/ml/segmentation/", "PyTorch MNv4-Conv-M-FPN, loss, augmentation, trainer"),
            ("backend/app/ml/combined/", "Box–mask association &amp; calibrated morphometrics"),
            ("backend/app/ml/evaluation/", "GT-only Precision/Recall/F1/mAP/mIoU/Dice/BF1"),
            ("backend/app/ml/classical_cv.py", "Deterministic OpenCV morphometric fallback engine"),
            ("backend/app/workers/", "Celery + Redis + ThreadPoolExecutor job runner"),
            ("backend/app/services/<br/>demo_service.py", "12-sample synthetic microscopy Quick Demo generator"),
            ("backend/app/reports/", "ReportLab scientific PDF + Matplotlib + CSV exporter"),
            ("frontend/src/pages/", "14 dashboard/analysis modules + auth &amp; profile views"),
            ("tests/test_api_e2e.py", "End-to-end API, RBAC, honesty, demo &amp; PDF tests"),
        ],
        [1.56 * inch, 1.94 * inch],
        header_center=True,
        section_heading="APPENDIX E<br/>CODEBASE MODULE INVENTORY",
    ))

    story.append(Paragraph("APPENDIX F<br/>SAMPLE REST API CONTRACT PAYLOADS", s_h1))
    story.append(Paragraph(
        "Representative JSON request and response contracts illustrating honest model-readiness reporting and engine selection:",
        s_body0,
    ))
    story.append(algo_box(
        "<b>POST /api/analysis/combined</b> (Request)<br/>"
        "<font face='Courier' size='6.4'>{<br/>"
        "&nbsp;&nbsp;\"image_id\": 12,<br/>"
        "&nbsp;&nbsp;\"conf_threshold\": 0.25,<br/>"
        "&nbsp;&nbsp;\"iou_threshold\": 0.45,<br/>"
        "&nbsp;&nbsp;\"engine\": \"auto\"  // \"auto\" | \"classical_cv\" | \"trained\"<br/>"
        "}</font><br/><br/>"
        "<b>GET /api/analysis/models/status</b> (Response — No Weights)<br/>"
        "<font face='Courier' size='6.4'>{<br/>"
        "&nbsp;&nbsp;\"detection\": {\"status\": \"MODEL NOT CONFIGURED\", \"weights_found\": false},<br/>"
        "&nbsp;&nbsp;\"segmentation\": {\"status\": \"MODEL NOT CONFIGURED\", \"weights_found\": false},<br/>"
        "&nbsp;&nbsp;\"classical_cv\": {\"status\": \"READY\", \"available\": true},<br/>"
        "&nbsp;&nbsp;\"live_ready\": false<br/>"
        "}</font>"
    ))

    story.append(tbl_block(
        "TABLE XVI<br/>STEP-BY-STEP REPRODUCIBILITY &amp; VALIDATION CHECKLIST",
        [
            ("Step", "Action Required", "Verification Signal"),
            ("1", "Copy .env.example to .env &amp; set DB URL", "PostgreSQL/SQLite URI valid"),
            ("2", "Run alembic upgrade head", "18 tables + alembic_version"),
            ("3", "Verify /api/health &amp; Swagger /docs", "HTTP 200 status ok"),
            ("4", "Login via 5 seeded RBAC accounts", "Scoped perms + HTTP 403 tests"),
            ("5", "Test Quick Demo (12 samples)", "DEMO DATA badges + PDF/CSV"),
            ("6", "Upload real JPG/PNG/TIFF captures", "Native W×H + calibration flag"),
            ("7", "Run Auto/OpenCV CV live analysis", "Real masks/boxes persisted"),
            ("8", "Train &amp; mount .pt / .pth weights", "models/status live_ready=true"),
            ("9", "Run GT evaluation &amp; ablations", "Populate Table X &amp; VI metrics"),
        ],
        [0.34 * inch, 1.72 * inch, 1.44 * inch],
        center_cols=(0,), header_center=True,
        section_heading="APPENDIX G<br/>LIVE DEPLOYMENT &amp; REPRODUCIBILITY CHECKLIST",
    ))

    story.append(tbl_block(
        "TABLE XVII<br/>GLOSSARY OF KEY MATHEMATICAL SYMBOLS AND ACRONYMS",
        [
            ("Symbol / Term", "Definition"),
            ("C2–C5 / P2–P5", "Encoder &amp; FPN multi-scale feature levels (stride 4–32)"),
            ("UIB", "Universal Inverted Bottleneck (MobileNetV4 block)"),
            ("d_fpn", "Unified FPN lateral projection width (128 ch)"),
            ("Z_b, A_b", "Auxiliary boundary logit &amp; sigmoid attention map"),
            ("B, Y, Z_s", "Boundary edge target, GT mask, semantic logits"),
            ("λ_d, λ_b", "Dice (1.0) &amp; Boundary BCE (0.5) loss weights"),
            ("s (µm/px)", "Optical scale calibration factor (explicitly supplied)"),
            ("d_eq (µm)", "Circular equivalent diameter = sqrt(4·A / π)"),
            ("τ_conf / τ_iou", "Detection confidence &amp; NMS IoU thresholds"),
            ("BF1 / mIoU", "Boundary F1 (2 px tol.) &amp; mean Intersection-over-Union"),
            ("RBAC / JWT", "Role-Based Access Control / JSON Web Token"),
        ],
        [0.98 * inch, 2.52 * inch],
        header_center=True,
        section_heading="NOMENCLATURE AND ABBREVIATIONS",
    ))

    story.append(Paragraph("DATA AND ETHICS STATEMENT", s_h1))
    story.append(Paragraph(
        "All synthetic microscopic imagery and precomputed detections shown in Figs. 5, 6, 7, 12, and 13 are deterministically "
        "generated software demonstration artifacts explicitly marked <i>DEMO DATA</i>; they do not represent empirical field "
        "observations. No neural-network accuracy percentages, confusion matrices, or ablation gains are fabricated or claimed "
        "prior to evaluation against annotated ground-truth microplastic datasets.",
        s_body0,
    ))

    # =======================================================================
    # REFERENCES (18 CANONICAL, VERIFIED CITATIONS)
    # =======================================================================
    story.append(PageBreak())
    story.append(Paragraph("REFERENCES", s_h1))
    refs = [
        "[1] R. C. Thompson, Y. Olsen, R. P. Mitchell, A. Davis, S. J. Rowland, A. W. G. John, D. McGonigle, and A. E. Russell, “Lost at sea: Where is all the plastic?,” <i>Science</i>, vol. 304, no. 5672, p. 838, 2004.",
        "[2] J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, “You only look once: Unified, real-time object detection,” in <i>Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)</i>, 2016, pp. 779–788.",
        "[3] O. Ronneberger, P. Fischer, and T. Brox, “U-Net: Convolutional networks for biomedical image segmentation,” in <i>Proc. Int. Conf. Med. Image Comput. Comput.-Assist. Interv. (MICCAI)</i>, 2015, pp. 234–241.",
        "[4] T.-Y. Lin, P. Dollár, R. Girshick, K. He, B. Hariharan, and S. Belongie, “Feature pyramid networks for object detection,” in <i>Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)</i>, 2017, pp. 2117–2125.",
        "[5] D. Qin, C. Leichner, M. Delakis, M. Fornoni, S. Luo, F. Yang, W. Wang, C. Banbury, C. Ye, B. Akin, V. Aggarwal, T. Zhu, D. Moro, and A. Howard, “MobileNetV4: Universal models for the mobile ecosystem,” in <i>Proc. Eur. Conf. Comput. Vis. (ECCV)</i>, 2024.",
        "[6] F. Milletari, N. Navab, and S.-A. Ahmadi, “V-Net: Fully convolutional neural networks for volumetric medical image segmentation,” in <i>Proc. 4th Int. Conf. 3D Vis. (3DV)</i>, 2016, pp. 565–571.",
        "[7] C. H. Sudre, W. Li, T. Vercauteren, S. Ourselin, and M. J. Cardoso, “Generalised Dice overlap as a deep learning loss function for highly unbalanced segmentations,” in <i>Deep Learning in Medical Image Analysis (DLMIA)</i>, 2017, pp. 240–248.",
        "[8] G. Csurka, D. Larlus, and F. Perronnin, “What is a good evaluation measure for semantic segmentation?,” in <i>Proc. Brit. Mach. Vis. Conf. (BMVC)</i>, 2013.",
        "[9] N. Otsu, “A threshold selection method from gray-level histograms,” <i>IEEE Trans. Syst., Man, Cybern.</i>, vol. 9, no. 1, pp. 62–66, Jan. 1979.",
        "[10] G. Bradski, “The OpenCV library,” <i>Dr. Dobb’s J. Softw. Tools</i>, vol. 25, no. 11, pp. 120–123, 2000.",
        "[11] M. Cole, P. Lindeque, C. Halsband, and T. S. Galloway, “Microplastics as contaminants in the marine environment: A review,” <i>Mar. Pollut. Bull.</i>, vol. 62, no. 12, pp. 2588–2597, 2011.",
        "[12] V. Hidalgo-Ruz, L. Gutow, R. C. Thompson, and M. Thiel, “Microplastics in the marine environment: A review of the methods used for identification and quantification,” <i>Environ. Sci. Technol.</i>, vol. 46, no. 6, pp. 3060–3075, 2012.",
        "[13] S. Primpke, S. H. Christiansen, W. Cowger, H. De Frond, A. Deshpande, M. Fischer, E. B. Holland, M. Meyns, B. A. O’Donnell, B. E. Ossmann, M. Pittroff, G. Sarau, B. M. Scholz-Böttcher, and K. J. Wiggin, “Critical assessment of analytical methods for the harmonized and cost-efficient analysis of microplastics,” <i>Appl. Spectrosc.</i>, vol. 74, no. 9, pp. 1012–1047, 2020.",
        "[14] L. Lorenzo-Navarro, M. Castrillón-Santana, E. Gómez, A. Herrera, and P. A. Marín-Reyes, “Automatic counting and classification of microplastic particles,” in <i>Proc. 7th Int. Conf. Pattern Recognit. Appl. Methods (ICPRAM)</i>, 2018.",
        "[15] M. Everingham, L. Van Gool, C. K. I. Williams, J. Winn, and A. Zisserman, “The Pascal Visual Object Classes (VOC) challenge,” <i>Int. J. Comput. Vis.</i>, vol. 88, no. 2, pp. 303–338, 2010.",
        "[16] S. Ren, K. He, R. Girshick, and J. Sun, “Faster R-CNN: Towards real-time object detection with region proposal networks,” <i>IEEE Trans. Pattern Anal. Mach. Intell.</i>, vol. 39, no. 6, pp. 1137–1149, Jun. 2017.",
        "[17] H. Kervadec, J. Bouchtiba, C. Desrosiers, E. Granger, J. Dolz, and I. Ben Ayed, “Boundary loss for highly unbalanced segmentation,” <i>Med. Image Anal.</i>, vol. 67, p. 101851, 2021.",
        "[18] T.-Y. Lin, M. Maire, S. Belongie, J. Hays, P. Perona, D. Ramanan, P. Dollár, and C. L. Zitnick, “Microsoft COCO: Common objects in context,” in <i>Proc. Eur. Conf. Comput. Vis. (ECCV)</i>, 2014, pp. 740–755.",
    ]
    for r in refs:
        story.append(Paragraph(r, s_ref))

    doc.build(story)
    # Clean temporary CV images
    for p in ("_tmp_cv_det.png", "_tmp_cv_msk.png", "_tmp_cv_ov.png"):
        tp = ASSET_DIR / p
        if tp.exists():
            tp.unlink()

    # Check page count
    from reportlab.pdfgen import canvas as _c  # noqa
    import re
    raw = OUT_PDF.read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page\b", raw))
    print(f"GENERATED: {OUT_PDF} | SIZE: {OUT_PDF.stat().st_size} bytes | PAGES: {pages}")


if __name__ == "__main__":
    build_15_page_pdf()
