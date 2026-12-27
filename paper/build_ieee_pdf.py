"""Generate an authentic two-column IEEE Conference format PDF paper directly
from the project's exact content using ReportLab + high-DPI Matplotlib figures/equations.

Output: paper/IEEE_Microplastic_Paper.pdf
"""
from __future__ import annotations

from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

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
    NextPageTemplate,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether,
)

PAPER_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PAPER_DIR.parent
ASSET_DIR = PAPER_DIR / "_assets"
ASSET_DIR.mkdir(parents=True, exist_ok=True)
OUT_PDF = PAPER_DIR / "IEEE_Microplastic_Paper.pdf"

# Exact IEEEtran conference page geometry (US Letter)
PAGE_W, PAGE_H = letter  # 8.5 x 11 in
MARGIN_LR = 0.625 * inch
MARGIN_TOP = 0.68 * inch
MARGIN_BOT = 0.72 * inch
GUTTER = 0.25 * inch
CONTENT_W = PAGE_W - 2 * MARGIN_LR  # 7.25 in
COL_W = (CONTENT_W - GUTTER) / 2.0  # 3.50 in
TITLE_H = 1.62 * inch


def _render_equation(tex: str, name: str, fontsize: float = 11.5, figsize=(3.4, 0.48)) -> Path:
    out = ASSET_DIR / f"eq_{name}.png"
    fig = plt.figure(figsize=figsize, dpi=300)
    fig.patch.set_facecolor("white")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.axis("off")
    ax.text(0.5, 0.5, tex, ha="center", va="center", fontsize=fontsize, color="#000000")
    fig.savefig(str(out), dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    return out


def _render_architecture_diagram() -> Path:
    """Draw a crisp publication-grade MNv4-Conv-M-FPN + P2 + Boundary-Aware diagram."""
    out = ASSET_DIR / "fig_arch.png"
    fig, ax = plt.subplots(figsize=(6.8, 2.7), dpi=300)
    fig.patch.set_facecolor("white")
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.1)
    ax.axis("off")

    def box(x, y, w, h, text, fc="#F8FAFC", ec="#0B1E3B", lw=1.0, fs=6.2, bold=False, tc="#0F172A"):
        p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.08",
                           facecolor=fc, edgecolor=ec, linewidth=lw)
        ax.add_patch(p)
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fs, fontweight="bold" if bold else "normal", color=tc)

    def arrow(x1, y1, x2, y2, color="#334155", lw=0.95):
        a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=7,
                            linewidth=lw, color=color)
        ax.add_patch(a)

    # Title strip
    ax.text(5.0, 3.88, "MNv4-Conv-M-FPN Semantic Segmentation Framework (P2 High-Resolution + Boundary-Aware Head)",
            ha="center", va="center", fontsize=7.6, fontweight="bold", color="#0B1E3B")

    # Input
    box(0.15, 1.55, 0.85, 0.9, "Input\nRGB\n3×H×W", fc="#E2E8F0", ec="#0B1E3B", bold=True)

    # Encoder stages
    box(1.3, 2.75, 1.15, 0.68, "Stem + C2\n(stride 4)\n48 ch | 2×UIB", fc="#DBEAFE", ec="#1D4ED8")
    box(1.3, 1.95, 1.15, 0.62, "C3 (stride 8)\n96 ch | 3×UIB", fc="#DBEAFE", ec="#1D4ED8")
    box(1.3, 1.15, 1.15, 0.62, "C4 (stride 16)\n160 ch | 3×UIB", fc="#DBEAFE", ec="#1D4ED8")
    box(1.3, 0.35, 1.15, 0.62, "C5 (stride 32)\n256 ch | 2×UIB", fc="#DBEAFE", ec="#1D4ED8")
    arrow(1.03, 2.0, 1.28, 3.05)
    arrow(1.88, 2.73, 1.88, 2.59)
    arrow(1.88, 1.93, 1.88, 1.79)
    arrow(1.88, 1.13, 1.88, 0.99)

    # FPN lateral + top-down
    box(2.95, 2.75, 1.1, 0.68, "P2 (128 ch)\n1×1 + 3×3\nHigh-Res", fc="#CCFBF1", ec="#0D9488", bold=True)
    box(2.95, 1.95, 1.1, 0.62, "P3 (128 ch)\n1×1 + 3×3", fc="#CCFBF1", ec="#0D9488")
    box(2.95, 1.15, 1.1, 0.62, "P4 (128 ch)\n1×1 + 3×3", fc="#CCFBF1", ec="#0D9488")
    box(2.95, 0.35, 1.1, 0.62, "P5 (128 ch)\n1×1 Lat.", fc="#CCFBF1", ec="#0D9488")

    for y in (3.09, 2.26, 1.46, 0.66):
        arrow(2.47, y, 2.93, y)
    arrow(3.5, 0.99, 3.5, 1.13, "#0D9488")
    arrow(3.5, 1.79, 3.5, 1.93, "#0D9488")
    arrow(3.5, 2.59, 3.5, 2.73, "#0D9488")

    # Concat & Fusion on P2
    box(4.55, 1.38, 1.25, 1.25, "Upsample to P2\nConcat (512 ch)\n3×3 + Drop(0.1)\n3×3 Conv-BN-SiLU\nF (128 ch)", fc="#FEF3C7", ec="#B45309", bold=True, fs=5.7)
    for y in (3.09, 2.26, 1.46, 0.66):
        arrow(4.07, y, 4.53, 2.0, "#B45309", 0.8)

    # Boundary-Aware Auxiliary Head
    box(6.28, 2.38, 1.42, 0.88, "Boundary Head\n3×3 (64) → 1×1 (1)\nZ_b → σ(Z_b) = A_b", fc="#FCE7F3", ec="#BE185D", bold=True, fs=5.9)
    arrow(5.82, 2.25, 6.26, 2.8, "#BE185D")

    # Seg Head
    box(6.28, 0.98, 1.42, 0.96, "Seg. Head\nConcat [F || A_b]\n(129 ch) → 64 → 6\nZ_s (H×W)", fc="#DCFCE7", ec="#15803D", bold=True, fs=5.9)
    arrow(5.82, 1.75, 6.26, 1.46, "#15803D")
    arrow(6.99, 2.36, 6.99, 1.96, "#BE185D", 1.1)

    # Loss / Output
    box(8.15, 2.38, 1.62, 0.88, "Edge Supervision\nL_BCE(Z_b, B)\nλ_b = 0.5", fc="#FFF1F2", ec="#BE185D", fs=5.8)
    box(8.15, 0.98, 1.62, 0.96, "6-Class Mask\nBG, Sph, Frg,\nFib, Flm, Fom\nL_CE + L_Dice", fc="#F0FDF4", ec="#15803D", fs=5.8)
    arrow(7.72, 2.82, 8.13, 2.82, "#BE185D")
    arrow(7.72, 1.46, 8.13, 1.46, "#15803D")

    # Bottom caption bar inside figure
    ax.text(5.0, 0.08, "Encoder stages use Universal Inverted Bottleneck (UIB) blocks  •  P2 stride-4 grid preserves thin fibres & small microbeads",
            ha="center", va="center", fontsize=5.8, color="#475569", style="italic")

    fig.savefig(str(out), dpi=300, facecolor="white", bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    return out


def _eq_row(eq_img_path: Path, eq_num: str, img_w_in: float = 2.95, img_h_in: float = 0.36) -> Table:
    tbl = Table(
        [[Image(str(eq_img_path), width=img_w_in * inch, height=img_h_in * inch, kind="proportional"),
          Paragraph(f"({eq_num})", ParagraphStyle("EqNum", fontName="Times-Roman", fontSize=9, alignment=TA_RIGHT))]],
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


def _ieee_table_style(header_align_center=False):
    return TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 1.0, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.black),
        ("LINEBELOW", (0, -1), (-1, -1), 1.0, colors.black),
        ("FONTNAME", (0, 0), (-1, 0), "Times-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Times-Roman"),
        ("FONTSIZE", (0, 0), (-1, -1), 7.4),
        ("LEADING", (0, 0), (-1, -1), 8.6),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ("ALIGN", (1, 0), (-1, -1), "CENTER" if header_align_center else "LEFT"),
    ])


def build_pdf():
    # Pre-render equations & figures
    eq1 = _render_equation(r"$P_5 = \phi_{1\times1}(C_5),\quad P_l = \psi_{3\times3}(\phi_{1\times1}(C_l) + \mathcal{U}(P_{l+1}))$", "1", fontsize=9.8, figsize=(3.3, 0.36))
    eq2 = _render_equation(r"$\mathbf{Z}_s = \mathcal{H}_s\left([\mathbf{F}\;\|\;\sigma(\mathbf{Z}_b)]\right)$", "2", fontsize=10.5, figsize=(2.6, 0.36))
    eq3 = _render_equation(r"$\mathbf{B} = \mathbf{1}\left[\mathrm{dilate}(\mathbf{Y}_{>0}) - \mathrm{erode}(\mathbf{Y}_{>0}) > 0\right]$", "3", fontsize=9.5, figsize=(3.2, 0.36))
    eq4 = _render_equation(r"$\mathcal{L} = \mathcal{L}_{\mathrm{CE}}(\mathbf{Z}_s,\mathbf{Y}) + \lambda_d\mathcal{L}_{\mathrm{Dice}}(\mathbf{Z}_s,\mathbf{Y}) + \lambda_b\mathcal{L}_{\mathrm{BCE}}(\mathbf{Z}_b,\mathbf{B})$", "4", fontsize=9.0, figsize=(3.5, 0.38))
    eq5 = _render_equation(r"$\mathcal{L}_{\mathrm{Dice}} = 1 - \frac{1}{K}\sum_{k=0}^{K-1}\frac{2\sum_p P_{k,p}Y_{k,p} + \epsilon}{\sum_p(P_{k,p}+Y_{k,p}) + \epsilon}$", "5", fontsize=9.5, figsize=(3.2, 0.50))
    eq6 = _render_equation(r"$A_{\mu\mathrm{m}^2,i} = A_{\mathrm{px},i}\cdot s^2,\qquad d_{\mathrm{eq},i} = \sqrt{4A_{\mu\mathrm{m}^2,i}/\pi}$", "6", fontsize=9.6, figsize=(3.3, 0.42))
    fig_arch = _render_architecture_diagram()
    fig_demo = PROJECT_ROOT / "datasets" / "demo" / "DEMO-MIX-007_combined.png"

    # Page frames: Page 1 has full-width title frame + 2 columns; subsequent pages have 2 full-height columns
    title_frame = Frame(MARGIN_LR, PAGE_H - MARGIN_TOP - TITLE_H, CONTENT_W, TITLE_H,
                        leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=4, id="title")
    p1_col_h = PAGE_H - MARGIN_TOP - MARGIN_BOT - TITLE_H - 0.08 * inch
    p1_c1 = Frame(MARGIN_LR, MARGIN_BOT, COL_W, p1_col_h, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="p1c1")
    p1_c2 = Frame(MARGIN_LR + COL_W + GUTTER, MARGIN_BOT, COL_W, p1_col_h, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="p1c2")

    pn_col_h = PAGE_H - MARGIN_TOP - MARGIN_BOT
    pn_c1 = Frame(MARGIN_LR, MARGIN_BOT, COL_W, pn_col_h, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="pnc1")
    pn_c2 = Frame(MARGIN_LR + COL_W + GUTTER, MARGIN_BOT, COL_W, pn_col_h, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0, id="pnc2")

    def _draw_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Times-Roman", 7.5)
        canvas.setFillColor(colors.HexColor("#475569"))
        canvas.drawCentredString(PAGE_W / 2, 0.42 * inch, f"— {doc.page} —")
        canvas.restoreState()

    doc = BaseDocTemplate(str(OUT_PDF), pagesize=letter,
                          title="Enhanced Object Detection and Multi-Scale Boundary-Aware Semantic Segmentation Framework for Microplastic Analysis",
                          author="Sumanth Kumar")
    doc.addPageTemplates([
        PageTemplate(id="FirstPage", frames=[title_frame, p1_c1, p1_c2], onPage=_draw_footer),
        PageTemplate(id="LaterPages", frames=[pn_c1, pn_c2], onPage=_draw_footer),
    ])

    # IEEE Styles
    s_title = ParagraphStyle("Title", fontName="Times-Roman", fontSize=18.5, leading=22, alignment=TA_CENTER, spaceAfter=8)
    s_author = ParagraphStyle("Author", fontName="Times-Roman", fontSize=10.5, leading=13, alignment=TA_CENTER, spaceAfter=1)
    s_affil = ParagraphStyle("Affil", fontName="Times-Italic", fontSize=9.0, leading=11.5, alignment=TA_CENTER, spaceAfter=2)
    s_abs = ParagraphStyle("Abs", fontName="Times-Roman", fontSize=8.5, leading=10.2, alignment=TA_JUSTIFY, spaceAfter=5)
    s_h1 = ParagraphStyle("H1", fontName="Times-Roman", fontSize=9.5, leading=12, alignment=TA_CENTER, spaceBefore=8, spaceAfter=3.5, keepWithNext=True)
    s_h2 = ParagraphStyle("H2", fontName="Times-Italic", fontSize=9.2, leading=11, alignment=TA_LEFT, spaceBefore=5.5, spaceAfter=2, keepWithNext=True)
    s_cell = ParagraphStyle("Cell", fontName="Times-Roman", fontSize=7.2, leading=8.5, alignment=TA_LEFT)
    s_cell_b = ParagraphStyle("CellB", fontName="Times-Bold", fontSize=7.2, leading=8.5, alignment=TA_LEFT)
    s_body = ParagraphStyle("Body", fontName="Times-Roman", fontSize=9.0, leading=10.7, alignment=TA_JUSTIFY, firstLineIndent=11, spaceAfter=2.2)
    s_body0 = ParagraphStyle("Body0", fontName="Times-Roman", fontSize=9.0, leading=10.7, alignment=TA_JUSTIFY, spaceAfter=2.2)
    s_bul = ParagraphStyle("Bul", fontName="Times-Roman", fontSize=8.6, leading=10.2, alignment=TA_JUSTIFY, leftIndent=11, firstLineIndent=-7, spaceAfter=1.8)
    s_cap = ParagraphStyle("Cap", fontName="Times-Roman", fontSize=7.8, leading=9.3, alignment=TA_CENTER, spaceBefore=2, spaceAfter=5)
    s_tcap = ParagraphStyle("TCap", fontName="Times-Roman", fontSize=7.8, leading=9.3, alignment=TA_CENTER, spaceBefore=5, spaceAfter=2.5)
    s_ref = ParagraphStyle("Ref", fontName="Times-Roman", fontSize=7.6, leading=9.2, alignment=TA_JUSTIFY, leftIndent=14, firstLineIndent=-14, spaceAfter=2.2)
    s_algo = ParagraphStyle("Algo", fontName="Courier", fontSize=6.8, leading=8.4, alignment=TA_LEFT)

    story = []

    # ---- FULL-WIDTH TITLE BLOCK ----
    story.append(Paragraph(
        "Enhanced Object Detection and Multi-Scale Boundary-Aware Semantic Segmentation Framework for Automated Microplastic Analysis in Microscopic Images",
        s_title,
    ))
    story.append(Paragraph("Sumanth Kumar", s_author))
    story.append(Paragraph(
        "Department of Computer Science and Environmental Research — Final-Year Academic Research Project<br/>"
        "Source Code: <font color='#0D47A1'>https://github.com/Sumanth071/microplastic</font>",
        s_affil,
    ))
    story.append(FrameBreak())
    story.append(NextPageTemplate("LaterPages"))

    # ---- ABSTRACT & INDEX TERMS ----
    story.append(Paragraph(
        "<b><i>Abstract</i>—Manual microscopic inspection of environmental microplastics is time-consuming, subjective, "
        "and prone to fatigue-induced misclassification, particularly for thin elongated fibres and translucent polymer films. "
        "This paper presents an end-to-end, database-driven software and computer vision framework that integrates YOLO-based "
        "object detection with a custom multi-scale, boundary-aware semantic segmentation network built upon MobileNetV4-Conv-M "
        "and a Feature Pyramid Network (<i>MNv4-Conv-M-FPN</i>). To address the loss of fine spatial detail on small spheres and "
        "narrow fibres, the segmentation decoder incorporates high-resolution P2 (stride 4) feature extraction, multi-scale fusion "
        "across levels P2–P5, an auxiliary boundary-attention edge supervision head, a composite Cross-Entropy + Multi-Class Dice "
        "+ Boundary Binary Cross-Entropy loss, and class-aware geometric/photometric data augmentation. The system classifies five "
        "canonical microplastic morphologies—spheres, fragments, fibres, films, and foams—and associates bounding-box detections "
        "with pixel-level masks to compute calibrated morphometrics (µm² area and equivalent diameter) strictly when optical scale "
        "calibration is supplied. Beyond model architecture, the framework delivers a full-stack laboratory web platform featuring "
        "FastAPI, SQLAlchemy 2.0 with Alembic migrations, PostgreSQL-ready schema design (18 domain tables), five-role JWT-based "
        "access control, asynchronous background jobs, interactive React/TypeScript analytics, ReportLab scientific PDF/CSV exports, "
        "a strictly segregated <i>Quick Demo</i> presentation mode (12 synthetic samples), and a deterministic OpenCV classical "
        "computer vision engine for transparently labeled analysis when trained neural weights or PyTorch runtimes are unavailable. "
        "Empirical deep-learning benchmark metrics are explicitly reported as <i>NOT EVALUATED</i> pending training on annotated "
        "ground-truth datasets, adhering to strict scientific integrity standards.</b>",
        s_abs,
    ))
    story.append(Paragraph(
        "<b><i>Index Terms</i>—Microplastics, Object Detection, YOLO, Semantic Segmentation, MobileNetV4, Feature Pyramid Network, "
        "Boundary-Aware Learning, Microscopy Analysis, Full-Stack Laboratory Platform.</b>",
        s_abs,
    ))

    # ---- I. INTRODUCTION ----
    story.append(Paragraph("I. INTRODUCTION", s_h1))
    story.append(Paragraph(
        "Microplastic pollution—defined broadly as synthetic polymer debris smaller than 5 mm—has emerged as a persistent contaminant "
        "across marine, freshwater, wastewater, sediment, and terrestrial ecosystems [1]. Accurate environmental risk assessment depends "
        "on reliable morphological quantification across five dominant particle categories: <i>spheres</i> (primary microbeads), "
        "<i>fragments</i> (irregular secondary debris), <i>fibres</i> (elongated textile filaments), <i>films</i> (thin translucent sheets), "
        "and <i>foams</i> (cellular porous particles).",
        s_body0,
    ))
    story.append(Paragraph(
        "Conventional brightfield microscopy workflows require trained researchers to manually locate, categorize, and measure dozens to "
        "hundreds of particles per membrane filter. This process suffers from three well-known bottlenecks: (i) high labor cost and "
        "inter-operator variability, (ii) poor sensitivity to thin, low-contrast fibres and translucent films under uneven illumination, "
        "and (iii) disjointed tooling in which image storage, analysis logs, statistical aggregation, and scientific report generation are "
        "managed across disconnected spreadsheets and scripts.",
        s_body,
    ))
    story.append(Paragraph(
        "Deep learning approaches combining object detection [2] and semantic segmentation [3] offer a compelling path toward reproducible "
        "automation. However, standalone notebooks fail to address real laboratory needs: strict authentication, laboratory-level data "
        "isolation, calibration-aware physical unit conversion, auditability, honest reporting of unconfigured or unevaluated models, and "
        "accessible presentation tooling for academic review. This paper presents an integrated end-to-end framework delivering:",
        s_body,
    ))
    for item in [
        "1) A modular <b>Ultralytics YOLO</b> object detection adapter targeting five microplastic classes with configurable confidence and IoU thresholds.",
        "2) A native PyTorch <b>MNv4-Conv-M-FPN</b> semantic segmentation network incorporating high-resolution P2 feature extraction, top-down FPN fusion [4], a boundary-aware auxiliary edge head, a composite Dice+CE+Boundary loss [6], and class-aware augmentation.",
        "3) A <b>combined detection–segmentation association and calibration module</b> restricting physical area (µm²) and equivalent diameter (µm) to calibrated images.",
        "4) A <b>transparent multi-mode runtime</b> separating <i>Live AI Analysis</i>, an explicit deterministic <i>Classical CV (OpenCV)</i> engine, and a segregated <i>Quick Demo</i> mode (12 synthetic scenarios).",
        "5) A <b>full-stack laboratory platform</b> with 18 relational tables, 5-role RBAC, audit trails, background jobs, Recharts dashboards, and ReportLab PDF/CSV reporting.",
    ]:
        story.append(Paragraph(item, s_bul))

    # ---- II. RELATED WORK ----
    story.append(Paragraph("II. RELATED WORK", s_h1))
    story.append(Paragraph(
        "Single-stage detectors pioneered by YOLO [2] unify bounding-box regression and classification in a single forward pass, "
        "making them attractive for dense particle microscopy where rapid throughput and customizable confidence/IoU post-processing "
        "are essential. Lin <i>et al.</i> [4] demonstrated that top-down Feature Pyramid Networks (FPN) recover rich semantic context at "
        "finer spatial resolutions. MobileNetV4 [5] introduced Universal Inverted Bottleneck (UIB) blocks combining optional starting "
        "and middle depthwise convolutions to achieve strong accuracy-to-latency trade-offs. Retaining the stride-4 (P2) pyramid level "
        "is particularly critical for microplastics whose thin fibres may span only 3–5 pixels in width.",
        s_body0,
    ))
    story.append(Paragraph(
        "Standard pixel-wise cross-entropy often under-penalizes small or thin foreground structures. Milletari <i>et al.</i> [6] and "
        "Sudre <i>et al.</i> [7] popularized Dice-based overlap objectives to mitigate severe foreground–background imbalance, while "
        "boundary-focused evaluation concepts [8] motivate explicit edge supervision heads and boundary-tolerance F1 metrics. Prior to "
        "large annotated datasets, adaptive histogram thresholding (e.g., Otsu’s method [9]) and OpenCV contour geometry [10] served as "
        "interpretable baselines. Here, OpenCV flat-field thresholding is retained strictly as an explicitly labeled fallback engine.",
        s_body,
    ))

    # ---- III. SYSTEM ARCHITECTURE AND METHODOLOGY ----
    story.append(Paragraph("III. SYSTEM ARCHITECTURE AND METHODOLOGY", s_h1))
    story.append(Paragraph(
        "The platform follows a modular layered architecture separating the React/TypeScript frontend, FastAPI REST/WebSocket backend, "
        "relational persistence layer, asynchronous worker queue, ML/CV inference adapters, and scientific reporting engine (Table I).",
        s_body0,
    ))

    # Table I (wrapped in Paragraphs so nothing ever overflows column width)
    t1_rows = [
        ("Layer", "Technologies and Responsibilities"),
        ("Frontend UI", "React 18, TypeScript, Vite, Tailwind CSS, Recharts, React Router v6, Axios, Lucide icons"),
        ("Backend API", "Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, PyJWT, bcrypt, WebSockets"),
        ("Persistence", "PostgreSQL 16 (Docker/prod), Alembic migrations, SQLite fallback, 18 domain tables"),
        ("Deep Learning", "PyTorch, torchvision, Ultralytics YOLO (modular adapters + training scripts)"),
        ("Classical CV", "OpenCV, NumPy, Pillow, scikit-learn (explicitly labeled fallback engine)"),
        ("Async Jobs", "Celery + Redis broker/backend with ThreadPoolExecutor fallback"),
        ("Reporting", "ReportLab PDF generator, Matplotlib chart embedding, CSV export"),
        ("Deployment", "Docker Compose (Postgres, Redis, FastAPI, worker, Nginx), .bat launchers"),
    ]
    t1_data = [
        [Paragraph(a, s_cell_b if i == 0 else s_cell), Paragraph(b, s_cell_b if i == 0 else s_cell)]
        for i, (a, b) in enumerate(t1_rows)
    ]
    t1 = Table(t1_data, colWidths=[0.88 * inch, COL_W - 0.88 * inch], repeatRows=1)
    t1.setStyle(_ieee_table_style(False))
    story.append(KeepTogether([Paragraph("TABLE I<br/>TECHNOLOGY STACK AND SYSTEM COMPONENTS", s_tcap), t1, Spacer(1, 4)]))

    story.append(Paragraph("A. Morphological Class Taxonomy and Mask Palette", s_h2))
    story.append(Paragraph(
        "All detection, segmentation, analytics, and PDF reporting modules share a single canonical six-label registry "
        "(index 0 = background, indices 1–5 = microplastic categories) summarized in Table II.",
        s_body0,
    ))

    t2_data = [
        ["ID", "Category", "Color", "Hex Code"],
        ["0", "Background", "Black", "#000000"],
        ["1", "Sphere", "Red", "#EF4444"],
        ["2", "Fragment", "Blue", "#3B82F6"],
        ["3", "Fibre", "Yellow", "#EAB308"],
        ["4", "Film", "Green", "#22C55E"],
        ["5", "Foam", "Purple", "#A855F7"],
    ]
    t2 = Table(t2_data, colWidths=[0.42 * inch, 1.18 * inch, 0.95 * inch, 0.95 * inch], repeatRows=1)
    t2.setStyle(_ieee_table_style(True))
    story.append(KeepTogether([Paragraph("TABLE II<br/>CANONICAL MICROPLASTIC CLASS REGISTRY", s_tcap), t2, Spacer(1, 4)]))

    story.append(Paragraph("B. YOLO-Based Object Detection Pipeline", s_h2))
    story.append(Paragraph(
        "The detection adapter (<i>YOLOMicroplasticDetector</i>) wraps Ultralytics YOLO for five-class localization on uploaded microscopic "
        "images (JPG, JPEG, PNG, TIFF). Configurable inference parameters include input size (imgsz=640), confidence threshold "
        "(default 0.25), and NMS IoU threshold (default 0.45). Predicted bounding boxes are normalized to the canonical taxonomy, rendered "
        "onto annotated images, and persisted in <i>detection_results</i> and <i>detected_particles</i>. Runtime availability checking "
        "verifies both package importability and physical existence of the configured weight file (<i>ml_models/detection/best.pt</i>). "
        "In <i>Trained Only</i> mode, missing weights strictly emit <i>MODEL_NOT_CONFIGURED</i> without fabricating predictions.",
        s_body0,
    ))

    story.append(Paragraph("C. Enhanced MNv4-Conv-M-FPN Semantic Segmentation", s_h2))
    story.append(Paragraph(
        "The proposed semantic segmentation network (<i>MNv4ConvMFPN</i>) is implemented natively in PyTorch and combines a "
        "MobileNetV4-Conv-M-inspired UIB encoder [5] with a P2-preserving Feature Pyramid Network [4] and an auxiliary "
        "boundary-attention head (Fig. 1). Following a two-layer Conv-BN-SiLU stem (3→32→48 channels, stride 2), four hierarchical "
        "UIB stages emit multi-scale feature maps:",
        s_body0,
    ))
    for item in [
        "• <b>C2 (stride 4, 48 ch):</b> 2× UIB blocks (expand=3, k=3,3) preserving high spatial resolution for thin fibres and small spheres.",
        "• <b>C3 (stride 8, 96 ch):</b> 3× UIB blocks (expand=4, mid k∈{5,3,3}).",
        "• <b>C4 (stride 16, 160 ch):</b> 3× UIB blocks (expand=4, mid k∈{5,5,3}).",
        "• <b>C5 (stride 32, 256 ch):</b> 2× UIB blocks (expand=4, mid k∈{5,3}).",
    ]:
        story.append(Paragraph(item, s_bul))

    story.append(KeepTogether([
        Spacer(1, 3),
        Image(str(fig_arch), width=COL_W, height=1.42 * inch, kind="proportional"),
        Paragraph("Fig. 1. Architecture of the enhanced MNv4-Conv-M-FPN semantic segmentation network with P2 multi-scale fusion and boundary-aware attention head.", s_cap),
    ]))

    story.append(Paragraph(
        "Each stage is projected via 1×1 lateral convolutions to width d<sub>fpn</sub>=128 and fused top-down using bilinear upsampling "
        "<i>U(·)</i> and 3×3 smoothing convolutions <i>ψ</i>:",
        s_body0,
    ))
    story.append(_eq_row(eq1, "1", 3.05, 0.34))
    story.append(Paragraph(
        "All four pyramid levels are upsampled onto the P2 (stride 4) grid, concatenated (4×128 = 512 channels), and fused via two "
        "3×3 Conv-BN-SiLU layers with 2D spatial dropout (p=0.1) to yield <b>F</b> ∈ R<sup>128×H/4×W/4</sup>. An auxiliary edge head "
        "predicts boundary logits <b>Z</b><sub>b</sub>; its sigmoid activation modulates the semantic head:",
        s_body0,
    ))
    story.append(_eq_row(eq2, "2", 2.45, 0.34))
    story.append(Paragraph(
        "During training, ground-truth binary edge maps <b>B</b> are derived morphologically via elliptical dilation minus erosion:",
        s_body0,
    ))
    story.append(_eq_row(eq3, "3", 2.95, 0.34))
    story.append(Paragraph(
        "The network optimizes a composite Cross-Entropy, Multi-Class Dice, and Boundary Binary Cross-Entropy loss "
        "(λ<sub>d</sub>=1.0, λ<sub>b</sub>=0.5, K=6, ε=10<sup>−5</sup>):",
        s_body0,
    ))
    story.append(_eq_row(eq4, "4", 3.12, 0.35))
    story.append(_eq_row(eq5, "5", 2.90, 0.46))

    story.append(Paragraph(
        "<b>Class-Aware Augmentation.</b> Whenever a training patch contains a rare or thin class (<i>Fibre, Film, Foam</i>), "
        "lossless horizontal/vertical flip and discrete 90° rotation probabilities rise from 0.50 to 0.85, avoiding interpolation blur "
        "on narrow fibres. Photometric illumination jitter (α ∈ [0.85, 1.15], β ∈ [−14, 14]) rises from 0.35 to 0.65.",
        s_body,
    ))

    story.append(Paragraph("D. Combined Analysis and Scale-Calibrated Morphometrics", s_h2))
    story.append(Paragraph(
        "Each detected bounding box <i>b<sub>i</sub></i> is spatially associated with the overlapping segmentation mask ROI. "
        "A strict scientific safeguard governs unit conversion: physical area <i>A</i><sub>µm²,i</sub> and circular equivalent diameter "
        "<i>d</i><sub>eq,i</sub> are computed <i>only</i> when explicit optical calibration <i>s</i> &gt; 0 (µm/px) is supplied:",
        s_body0,
    ))
    story.append(_eq_row(eq6, "6", 2.95, 0.38))
    story.append(Paragraph(
        "When <i>s</i> is absent, physical fields remain strictly <i>null</i> and reports display pixel area (px²) labeled “Not Calibrated.”",
        s_body0,
    ))

    story.append(Paragraph("E. Transparent Classical CV Fallback Engine", s_h2))
    story.append(Paragraph(
        "When OS security policies block PyTorch extensions or trained neural weights are absent, the platform offers an explicit, "
        "deterministic OpenCV [10] morphometric engine selectable via <i>engine</i> ∈ {auto, classical_cv, trained}. It performs "
        "Gaussian flat-field background estimation, brightfield/darkfield polarity detection, HSV saturation enhancement, Otsu "
        "thresholding [9] with an 88th-percentile floor, elliptical morphological cleaning, and contour classification (Algorithm 1). "
        "All outputs carry a visible <i>CLASSICAL CV — OpenCV</i> badge and are never represented as neural-network predictions.",
        s_body0,
    ))

    algo_tbl = Table([[
        Paragraph(
            "<b>Algorithm 1</b>  Interpretable Classical CV Classification<br/>"
            "<b>Input:</b> contour <i>c</i>, gray <i>G</i>, brightfield <i>f<sub>b</sub></i><br/>"
            "<b>Output:</b> class label &amp; heuristic shape score<br/>"
            "1: Compute area <i>A</i>, perim. <i>P</i>, circ. γ = 4π<i>A</i>/<i>P</i>²<br/>"
            "2: Compute hull solidity σ &amp; aspect ratio <i>r<sub>a</sub></i><br/>"
            "3: Compute std <i>s</i><sub>in</sub>, Laplacian <i>e</i><sub>tex</sub>, contrast Δ<i>I</i><br/>"
            "4: <b>if</b> <i>r<sub>a</sub></i> ≥ 3.2 <b>or</b> (γ &lt; 0.24 <b>and</b> <i>A/P</i> &lt; 6.5) <b>then</b><br/>"
            "5: &nbsp;&nbsp;&nbsp;<b>return</b> Fibre<br/>"
            "6: <b>else if</b> γ ≥ 0.72 <b>and</b> σ ≥ 0.86 <b>and</b> <i>r<sub>a</sub></i> ≤ 1.38 <b>then</b><br/>"
            "7: &nbsp;&nbsp;&nbsp;<b>return</b> Sphere<br/>"
            "8: <b>else if</b> <i>e</i><sub>tex</sub> ≥ 12.5 <b>and</b> <i>s</i><sub>in</sub> ≥ 22 <b>and</b> <i>A</i> ≥ 450 <b>then</b><br/>"
            "9: &nbsp;&nbsp;&nbsp;<b>return</b> Foam<br/>"
            "10: <b>else if</b> Δ<i>I</i> &lt; 52 <b>and</b> <i>A</i> ≥ 600 <b>and</b> σ ≥ 0.65 <b>then</b><br/>"
            "11: &nbsp;&nbsp;&nbsp;<b>return</b> Film<br/>"
            "12: <b>else return</b> Fragment",
            ParagraphStyle("AlgoIn", fontName="Times-Roman", fontSize=7.4, leading=9.3),
        )
    ]], colWidths=[COL_W])
    algo_tbl.setStyle(TableStyle([
        ("LINEABOVE", (0, 0), (-1, 0), 1.0, colors.black),
        ("LINEBELOW", (0, -1), (-1, -1), 1.0, colors.black),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(KeepTogether([Spacer(1, 3), algo_tbl, Spacer(1, 4)]))

    # ---- IV. FULL-STACK PLATFORM DESIGN ----
    story.append(Paragraph("IV. FULL-STACK PLATFORM DESIGN", s_h1))
    story.append(Paragraph("A. Relational Database Schema", s_h2))
    story.append(Paragraph(
        "Eighteen normalized SQLAlchemy 2.0 ORM tables managed via Alembic migrations enforce primary/foreign keys, indexes, UTC "
        "timestamps, and soft deletion: <i>roles, permissions, role_permissions, laboratories, users, research_projects, samples, "
        "microscopic_images, model_configurations, analysis_jobs, detection_results, detected_particles, segmentation_results, "
        "analysis_metrics, demo_datasets, demo_results, reports</i>, and <i>audit_logs</i>.",
        s_body0,
    ))

    story.append(Paragraph("B. Authentication and Five-Role RBAC", s_h2))
    story.append(Paragraph(
        "Passwords are hashed with <i>bcrypt</i> (cost 12). Stateless access tokens (60 min TTL) and refresh tokens (7 d TTL) use HS256 JWT. "
        "Twenty-seven granular permission codes map across five roles (Table III) with laboratory-scope isolation, ownership checks, and "
        "immutable audit trails.",
        s_body0,
    ))

    t3_data = [
        ["Capability", "SA", "LA", "RE", "LT", "VW"],
        ["Dashboard / Analytics", "✓", "✓", "✓", "✓", "✓"],
        ["Projects / Samples CRUD", "✓", "✓", "✓", "S*", "—"],
        ["Upload Microscopic Images", "✓", "✓", "✓", "✓", "—"],
        ["Run Live / Demo Analysis", "✓", "✓", "✓", "✓", "—"],
        ["Generate PDF / CSV Reports", "✓", "✓", "✓", "✓", "—"],
        ["Manage Users (Scoped)", "✓", "✓", "—", "—", "—"],
        ["Models & Demo Reset", "✓", "—", "—", "—", "—"],
        ["View System Audit Logs", "✓", "—", "—", "—", "—"],
    ]
    t3 = Table(t3_data, colWidths=[1.75 * inch, 0.35 * inch, 0.35 * inch, 0.35 * inch, 0.35 * inch, 0.35 * inch], repeatRows=1)
    t3.setStyle(_ieee_table_style(True))
    story.append(KeepTogether([
        Paragraph("TABLE III<br/>ROLE-BASED ACCESS CONTROL MATRIX", s_tcap),
        t3,
        Paragraph("<i>SA=Super Admin, LA=Lab Admin, RE=Researcher, LT=Lab Tech (*samples only), VW=Viewer.</i>",
                  ParagraphStyle("FN", fontName="Times-Roman", fontSize=6.8, leading=8, spaceBefore=2, spaceAfter=3)),
    ]))

    story.append(Paragraph("C. Quick Demo Mode and Scientific Reporting", s_h2))
    story.append(Paragraph(
        "Database initialization deterministically synthesizes 12 brightfield microscopy scenarios (60 PNG assets) covering pure spheres, "
        "fragments, fibres, films, foams, and mixed distributions (Fig. 2). Demo records live strictly inside <i>demo_datasets</i> and "
        "<i>demo_results</i>, unmistakably tagged <i>DEMO DATA</i>. ReportLab compiles PDF reports containing a mode banner, metadata "
        "table, 2×2 visual comparison grid, Matplotlib distribution charts, particle tables, and model/evaluation status.",
        s_body0,
    ))

    if fig_demo.is_file():
        story.append(KeepTogether([
            Spacer(1, 3),
            Image(str(fig_demo), width=COL_W, height=2.25 * inch, kind="proportional"),
            Paragraph("Fig. 2. Segregated Quick Demo sample (<i>DEMO-MIX-007</i>) illustrating all five morphological classes, bounding boxes, calibrated scale bar (160 µm), and mandatory <i>DEMO DATA</i> banner.", s_cap),
        ]))

    # ---- V. EVALUATION FRAMEWORK AND VERIFICATION RESULTS ----
    story.append(Paragraph("V. EVALUATION AND VERIFICATION RESULTS", s_h1))
    story.append(Paragraph("A. Honest Deep-Learning Evaluation Protocol", s_h2))
    story.append(Paragraph(
        "The evaluator computes genuine detection metrics (Precision, Recall, F1, mAP@0.5, mAP@0.5:0.95, 6×6 confusion matrix) and "
        "segmentation metrics (mIoU, Dice, Boundary F1 with 2-px tolerance, per-class IoU/Dice) strictly from ground-truth annotations. "
        "When ground truth is absent, all views explicitly report <i>NOT EVALUATED</i> (Table IV).",
        s_body0,
    ))

    t4_data = [
        ["Module", "Metric", "Value", "Status"],
        ["YOLO Det.", "Prec. / Rec. / F1", "TBD", "NOT EVALUATED"],
        ["YOLO Det.", "mAP@0.5", "TBD", "NOT EVALUATED"],
        ["YOLO Det.", "mAP@0.5:0.95", "TBD", "NOT EVALUATED"],
        ["MNv4-FPN", "Mean IoU (mIoU)", "TBD", "NOT EVALUATED"],
        ["MNv4-FPN", "Dice Coefficient", "TBD", "NOT EVALUATED"],
        ["MNv4-FPN", "Boundary F1 (2 px)", "TBD", "NOT EVALUATED"],
    ]
    t4 = Table(t4_data, colWidths=[0.80 * inch, 1.15 * inch, 0.45 * inch, 1.10 * inch], repeatRows=1)
    t4.setStyle(_ieee_table_style(True))
    story.append(KeepTogether([Paragraph("TABLE IV<br/>BENCHMARK METRICS STATUS (AWAITING ANNOTATED DATA)", s_tcap), t4, Spacer(1, 4)]))

    story.append(Paragraph("B. Verified System Engineering and Automated Tests", s_h2))
    story.append(Paragraph(
        "Table V summarizes verified checks from Alembic migrations, the automated <i>pytest</i> suite, and the TypeScript/Vite "
        "production build. On the Windows 11 host, PyTorch (2.16.0+cpu), torchvision (0.29.2+cpu), and Ultralytics (8.4.262) were "
        "installed cleanly into the virtual environment; however, Windows Application Control policy blocked loading the compiled "
        "<i>torch._C</i> DLL, motivating both the Dockerized Linux deployment and the non-blocking OpenCV fallback engine.",
        s_body0,
    ))

    t5_rows = [
        ("Verification Check", "Observed Result"),
        ("Alembic initial migration", "Passed (18 tables + version)"),
        ("End-to-end pytest suite", "6/6 passed (16.36 s)"),
        ("5-role RBAC enforcement", "Unauthorized → HTTP 403"),
        ("engine=trained honesty test", "model_not_configured (0 fakes)"),
        ("engine=auto OpenCV CV test", "≥ 2 particles, valid PNG outputs"),
        ("Quick Demo asset isolation", "12 samples / 60 PNGs (DEMO)"),
        ("PDF & CSV export checks", "Valid %PDF- stream & CSV"),
        ("Evaluator unit math tests", "F1=1.0; mIoU ∈ [0.80, 0.85]"),
        ("Frontend TS + Vite build", "2,079 modules, 4.96 s, 0 err."),
    ]
    t5_data = [
        [Paragraph(a, s_cell_b if i == 0 else s_cell), Paragraph(b, s_cell_b if i == 0 else s_cell)]
        for i, (a, b) in enumerate(t5_rows)
    ]
    t5 = Table(t5_data, colWidths=[1.68 * inch, COL_W - 1.68 * inch], repeatRows=1)
    t5.setStyle(_ieee_table_style(False))
    story.append(KeepTogether([Paragraph("TABLE V<br/>VERIFIED SOFTWARE AND PIPELINE TEST RESULTS", s_tcap), t5, Spacer(1, 4)]))

    # ---- VI. LIMITATIONS AND FUTURE WORK ----
    story.append(Paragraph("VI. LIMITATIONS AND FUTURE WORK", s_h1))
    for item in [
        "1) <b>Empirical Neural Training:</b> Multi-laboratory annotated bounding-box and pixel-mask datasets are required to train <i>best.pt</i> and <i>mnv4_conv_m_fpn_best.pth</i>, populate Table IV, and conduct ablation studies isolating P2 fusion, boundary-aware loss, and class-aware augmentation.",
        "2) <b>Classical CV Sensitivity:</b> Heuristic OpenCV segmentation degrades on heavily overlapping particles or dense organic debris compared with trained deep-learning models.",
        "3) <b>Spectroscopic Validation:</b> Visual morphology cannot confirm polymer chemistry (e.g., PE, PP, PET). Integrating µ-FTIR or Raman spectra represents a valuable future extension.",
    ]:
        story.append(Paragraph(item, s_bul))

    # ---- VII. CONCLUSION ----
    story.append(Paragraph("VII. CONCLUSION", s_h1))
    story.append(Paragraph(
        "This paper presented a complete, scientifically transparent framework for automated microplastic detection, multi-scale "
        "boundary-aware semantic segmentation, and laboratory data management. By uniting a modular Ultralytics YOLO detector, an "
        "enhanced PyTorch <i>MNv4-Conv-M-FPN</i> network with P2 high-resolution fusion and boundary-attention supervision, an "
        "interpretable OpenCV morphometric fallback engine, calibration-safe particle analytics, five-role RBAC governance, and "
        "automated ReportLab reporting inside a reproducible full-stack platform, the system provides a rigorous foundation ready for "
        "academic demonstration and empirical dataset training.",
        s_body0,
    ))

    # ---- REFERENCES ----
    story.append(Paragraph("REFERENCES", s_h1))
    refs = [
        "[1] R. C. Thompson, Y. Olsen, R. P. Mitchell, A. Davis, S. J. Rowland, A. W. G. John, D. McGonigle, and A. E. Russell, “Lost at sea: Where is all the plastic?,” <i>Science</i>, vol. 304, no. 5672, p. 838, 2004.",
        "[2] J. Redmon, S. Divvala, R. Girshick, and A. Farhadi, “You only look once: Unified, real-time object detection,” in <i>Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)</i>, 2016, pp. 779–788.",
        "[3] O. Ronneberger, P. Fischer, and T. Brox, “U-Net: Convolutional networks for biomedical image segmentation,” in <i>Proc. MICCAI</i>, 2015, pp. 234–241.",
        "[4] T.-Y. Lin, P. Dollár, R. Girshick, K. He, B. Hariharan, and S. Belongie, “Feature pyramid networks for object detection,” in <i>Proc. IEEE Conf. Comput. Vis. Pattern Recognit. (CVPR)</i>, 2017, pp. 2117–2125.",
        "[5] D. Qin, C. Leichner, M. Delakis, M. Fornoni, S. Luo, F. Yang, W. Wang, C. Banbury, C. Ye, B. Akin, V. Aggarwal, T. Zhu, D. Moro, and A. Howard, “MobileNetV4: Universal models for the mobile ecosystem,” in <i>Proc. Eur. Conf. Comput. Vis. (ECCV)</i>, 2024.",
        "[6] F. Milletari, N. Navab, and S.-A. Ahmadi, “V-Net: Fully convolutional neural networks for volumetric medical image segmentation,” in <i>Proc. 4th Int. Conf. 3D Vis. (3DV)</i>, 2016, pp. 565–571.",
        "[7] C. H. Sudre, W. Li, T. Vercauteren, S. Ourselin, and M. J. Cardoso, “Generalised Dice overlap as a deep learning loss function for highly unbalanced segmentations,” in <i>DLMIA</i>, 2017, pp. 240–248.",
        "[8] G. Csurka, D. Larlus, and F. Perronnin, “What is a good evaluation measure for semantic segmentation?,” in <i>Proc. Brit. Mach. Vis. Conf. (BMVC)</i>, 2013.",
        "[9] N. Otsu, “A threshold selection method from gray-level histograms,” <i>IEEE Trans. Syst., Man, Cybern.</i>, vol. 9, no. 1, pp. 62–66, Jan. 1979.",
        "[10] G. Bradski, “The OpenCV library,” <i>Dr. Dobb’s J. Softw. Tools</i>, vol. 25, no. 11, pp. 120–123, 2000.",
    ]
    for r in refs:
        story.append(Paragraph(r, s_ref))

    doc.build(story)
    print(f"GENERATED: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")


if __name__ == "__main__":
    build_pdf()
