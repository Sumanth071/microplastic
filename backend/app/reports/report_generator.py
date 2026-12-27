"""Scientific PDF and CSV report generation using ReportLab and Matplotlib."""
from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image as RLImage,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.core.config import settings
from app.core.constants import CLASS_COLORS_HEX, PARTICLE_CLASSES

NAVY = colors.HexColor("#0B1E3B")
TEAL = colors.HexColor("#0D9488")
AMBER = colors.HexColor("#B45309")
AMBER_BG = colors.HexColor("#FEF3C7")
TEAL_BG = colors.HexColor("#CCFBF1")
SLATE = colors.HexColor("#334155")
LIGHT_BG = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#CBD5E1")


def _build_distribution_chart(class_counts: Dict[str, int], out_path: Path) -> Optional[Path]:
    try:
        labels = [c for c in PARTICLE_CLASSES]
        values = [int(class_counts.get(c, 0)) for c in labels]
        bar_colors = [CLASS_COLORS_HEX[c] for c in labels]

        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 2.55), dpi=150)
        fig.patch.set_facecolor("white")

        bars = ax1.bar(labels, values, color=bar_colors, edgecolor="#0f172a", linewidth=0.6)
        ax1.set_title("Particle Count by Category", fontsize=9, fontweight="bold", color="#0B1E3B")
        ax1.set_ylabel("Count", fontsize=8)
        ax1.tick_params(axis="x", labelsize=7.5)
        ax1.tick_params(axis="y", labelsize=7.5)
        ax1.grid(axis="y", linestyle="--", alpha=0.35)
        for bar, val in zip(bars, values):
            ax1.text(bar.get_x() + bar.get_width() / 2, val + 0.08, str(val), ha="center", va="bottom", fontsize=7.5)

        nz_labels = [l for l, v in zip(labels, values) if v > 0]
        nz_values = [v for v in values if v > 0]
        nz_colors = [CLASS_COLORS_HEX[l] for l in nz_labels]
        if nz_values:
            ax2.pie(
                nz_values,
                labels=nz_labels,
                colors=nz_colors,
                autopct="%1.0f%%",
                startangle=140,
                textprops={"fontsize": 7.5},
            )
            ax2.set_title("Morphological Share (%)", fontsize=9, fontweight="bold", color="#0B1E3B")
        else:
            ax2.text(0.5, 0.5, "No particles detected", ha="center", va="center", fontsize=8, color="#64748b")
            ax2.axis("off")

        plt.tight_layout()
        fig.savefig(str(out_path), format="png", bbox_inches="tight")
        plt.close(fig)
        return out_path
    except Exception:
        return None


def _safe_rl_image(path_str: Optional[str], width_cm: float, height_cm: float):
    if not path_str:
        return Paragraph("<i>Image unavailable</i>", getSampleStyleSheet()["Normal"])
    p = Path(path_str)
    if not p.is_file():
        return Paragraph("<i>Image file missing</i>", getSampleStyleSheet()["Normal"])
    return RLImage(str(p), width=width_cm * cm, height=height_cm * cm, kind="proportional")


def generate_pdf_report(
    title: str,
    data_mode: str,  # "live" | "demo"
    metadata: Dict[str, Any],
    images: Dict[str, Optional[str]],  # original, detection, mask, combined
    class_counts: Dict[str, int],
    particles: List[Dict[str, Any]],
    pixel_counts: Optional[Dict[str, int]] = None,
    area_um2: Optional[Dict[str, float]] = None,
    model_info: Optional[Dict[str, Any]] = None,
    evaluation_metrics: Optional[Dict[str, Any]] = None,
    processing_time_ms: Optional[float] = None,
) -> tuple[str, int]:
    reports_dir = settings.storage_path / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    report_uid = uuid.uuid4().hex[:10].upper()
    pdf_path = reports_dir / f"MP_Report_{data_mode.upper()}_{report_uid}.pdf"
    chart_path = reports_dir / f"_tmp_chart_{report_uid}.png"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleCustom", parent=styles["Heading1"], fontSize=15, textColor=colors.white, spaceAfter=2
    )
    sub_style = ParagraphStyle(
        "SubCustom", parent=styles["Normal"], fontSize=8.5, textColor=colors.HexColor("#CBD5E1")
    )
    h2 = ParagraphStyle(
        "H2Custom", parent=styles["Heading2"], fontSize=11, textColor=NAVY, spaceBefore=10, spaceAfter=5
    )
    normal = ParagraphStyle("NormCustom", parent=styles["Normal"], fontSize=8.5, textColor=SLATE)
    small = ParagraphStyle("SmallCustom", parent=styles["Normal"], fontSize=7.5, textColor=SLATE)

    story: List[Any] = []

    # Header banner
    header_tbl = Table(
        [
            [
                Paragraph("Microplastic Detection & Semantic Segmentation Report", title_style),
            ],
            [
                Paragraph(
                    f"Enhanced YOLO Detection &amp; MNv4-Conv-M-FPN (P2 + Boundary-Aware) Framework  |  Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
                    sub_style,
                )
            ],
        ],
        colWidths=[18.0 * cm],
    )
    header_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (0, 0), 10),
                ("BOTTOMPADDING", (0, 1), (0, 1), 10),
            ]
        )
    )
    story.append(header_tbl)

    # Clear Mode Badge (LIVE AI ANALYSIS vs QUICK DEMO — DEMO DATA)
    is_demo = data_mode.lower() == "demo"
    badge_text = (
        "DATA SOURCE: QUICK DEMO MODE — PRECOMPUTED DEMO DATA (NOT LIVE AI MODEL INFERENCE)"
        if is_demo
        else "DATA SOURCE: LIVE AI ANALYSIS — ACTUAL TRAINED MODEL INFERENCE"
    )
    badge_tbl = Table([[Paragraph(f"<b>{badge_text}</b>", ParagraphStyle("Badge", parent=normal, fontSize=8.5, textColor=AMBER if is_demo else NAVY))]], colWidths=[18.0 * cm])
    badge_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), AMBER_BG if is_demo else TEAL_BG),
                ("BOX", (0, 0), (-1, -1), 0.8, AMBER if is_demo else TEAL),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(badge_tbl)
    story.append(Spacer(1, 0.35 * cm))

    # Metadata Summary Table
    story.append(Paragraph("1. Project &amp; Sample Metadata", h2))
    total_particles = sum(int(v) for v in class_counts.values())
    scale_val = metadata.get("scale_um_per_px")
    scale_str = f"{scale_val} µm/px (Calibrated)" if scale_val else "Not Calibrated (pixel area only)"
    meta_rows = [
        ["Report Title", title, "Sample ID", str(metadata.get("sample_code", "N/A"))],
        ["Research Project", str(metadata.get("project_title", "N/A")), "Laboratory", str(metadata.get("laboratory_name", "N/A"))],
        ["Magnification", str(metadata.get("magnification", "N/A")), "Scale Calibration", scale_str],
        ["Total Particles", str(total_particles), "Processing Time", f"{processing_time_ms:.1f} ms" if processing_time_ms is not None else "N/A"],
        ["Executed By", str(metadata.get("executed_by", "N/A")), "Analysis Date", str(metadata.get("analysis_date", "N/A"))],
    ]
    meta_tbl = Table(meta_rows, colWidths=[3.1 * cm, 6.0 * cm, 3.3 * cm, 5.6 * cm])
    meta_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                ("BACKGROUND", (2, 0), (2, -1), LIGHT_BG),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                ("TEXTCOLOR", (0, 0), (-1, -1), SLATE),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(meta_tbl)

    # Visual Outputs 2x2 Grid
    story.append(Paragraph("2. Visual Analysis Outputs", h2))
    img_grid = Table(
        [
            [
                _safe_rl_image(images.get("original"), 8.6, 6.2),
                _safe_rl_image(images.get("detection"), 8.6, 6.2),
            ],
            [
                Paragraph("<b>Original Microscopic Image</b>", small),
                Paragraph("<b>Object Detection (Bounding Boxes)</b>", small),
            ],
            [
                _safe_rl_image(images.get("mask"), 8.6, 6.2),
                _safe_rl_image(images.get("combined"), 8.6, 6.2),
            ],
            [
                Paragraph("<b>Semantic Segmentation Mask</b> (Red=Sphere, Blue=Fragment, Yellow=Fibre, Green=Film, Purple=Foam)", small),
                Paragraph("<b>Combined Detection + Segmentation Overlay</b>", small),
            ],
        ],
        colWidths=[9.0 * cm, 9.0 * cm],
    )
    img_grid.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOX", (0, 0), (0, 0), 0.5, BORDER),
                ("BOX", (1, 0), (1, 0), 0.5, BORDER),
                ("BOX", (0, 2), (0, 2), 0.5, BORDER),
                ("BOX", (1, 2), (1, 2), 0.5, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(img_grid)

    # Morphological Distribution Chart
    story.append(Paragraph("3. Morphological Category Distribution", h2))
    chart = _build_distribution_chart(class_counts, chart_path)
    if chart and chart.is_file():
        story.append(RLImage(str(chart), width=17.4 * cm, height=6.1 * cm, kind="proportional"))
        story.append(Spacer(1, 0.2 * cm))

    # Category Summary Table
    cat_header = ["Category", "Count", "Share (%)", "Mask Area (px)", "Physical Area (µm²)"]
    cat_rows = [cat_header]
    for cname in PARTICLE_CLASSES:
        cnt = int(class_counts.get(cname, 0))
        pct = f"{(cnt / total_particles * 100.0):.1f}%" if total_particles > 0 else "0.0%"
        px_val = str(pixel_counts.get(cname, 0)) if pixel_counts else "N/A"
        phys_val = f"{area_um2.get(cname, 0.0):.2f}" if (area_um2 and scale_val) else "Un-calibrated"
        cat_rows.append([cname, str(cnt), pct, px_val, phys_val])
    cat_rows.append(["Total", str(total_particles), "100.0%" if total_particles else "0.0%", str(sum(pixel_counts.get(c, 0) for c in PARTICLE_CLASSES)) if pixel_counts else "N/A", f"{sum(area_um2.get(c, 0.0) for c in PARTICLE_CLASSES):.2f}" if (area_um2 and scale_val) else "Un-calibrated"])
    cat_tbl = Table(cat_rows, colWidths=[3.8 * cm, 2.5 * cm, 2.7 * cm, 4.2 * cm, 4.8 * cm])
    cat_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), LIGHT_BG),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(cat_tbl)

    # Particle Detections Table
    story.append(Paragraph("4. Detected Particle Measurements", h2))
    if particles:
        p_rows = [["#", "Class", "Confidence", "BBox [x1, y1, x2, y2]", "Mask px", "Area (µm²)"]]
        for p in particles[:40]:
            bbox_str = f"[{p.get('x1',0):.0f}, {p.get('y1',0):.0f}, {p.get('x2',0):.0f}, {p.get('y2',0):.0f}]"
            area_str = f"{p['physical_area_um2']:.1f}" if (p.get("physical_area_um2") is not None and scale_val) else "—"
            mask_str = f"{p['mask_area_px']:.0f}" if p.get("mask_area_px") is not None else "—"
            p_rows.append(
                [
                    str(p.get("particle_index", "")),
                    str(p.get("class_name", "")),
                    f"{float(p.get('confidence', 0)):.3f}",
                    bbox_str,
                    mask_str,
                    area_str,
                ]
            )
        p_tbl = Table(p_rows, colWidths=[1.0 * cm, 3.0 * cm, 2.5 * cm, 5.5 * cm, 2.8 * cm, 3.2 * cm])
        p_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), TEAL),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT_BG]),
                    ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
                    ("TOPPADDING", (0, 0), (-1, -1), 3),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ]
            )
        )
        story.append(p_tbl)
    else:
        story.append(Paragraph("No individual particle detections recorded.", normal))

    # Model & Evaluation Section
    story.append(Paragraph("5. Model Architecture &amp; Evaluation Status", h2))
    mi = model_info or {}
    ev = evaluation_metrics or {"evaluation_status": "NOT_EVALUATED"}
    model_rows = [
        ["Detection Model", str(mi.get("detection_model", "YOLO Microplastic Detector")), "Segmentation Model", str(mi.get("segmentation_model", "MNv4-Conv-M-FPN (P2 + Boundary-Aware)"))],
        ["Evaluation Status", str(ev.get("evaluation_status", "NOT_EVALUATED")), "mAP@0.5 / mIoU", f"{ev.get('map_50') or 'N/A'} / {ev.get('miou') or 'N/A'}"],
    ]
    m_tbl = Table(model_rows, colWidths=[3.3 * cm, 5.7 * cm, 3.5 * cm, 5.5 * cm])
    m_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), LIGHT_BG),
                ("BACKGROUND", (2, 0), (2, -1), LIGHT_BG),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.8),
                ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(m_tbl)

    if ev.get("evaluation_status") == "NOT_EVALUATED":
        story.append(Spacer(1, 0.15 * cm))
        story.append(
            Paragraph(
                "<i>Note: Evaluation metrics are marked NOT_EVALUATED because ground-truth annotations were not supplied for this record. No accuracy values are fabricated.</i>",
                small,
            )
        )

    doc.build(story)
    if chart_path.exists():
        try:
            chart_path.unlink()
        except OSError:
            pass

    size = pdf_path.stat().st_size if pdf_path.is_file() else 0
    return str(pdf_path), size


def generate_csv_export(
    title: str,
    data_mode: str,
    particles: List[Dict[str, Any]],
) -> tuple[str, int]:
    reports_dir = settings.storage_path / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    uid = uuid.uuid4().hex[:10].upper()
    csv_path = reports_dir / f"MP_Export_{data_mode.upper()}_{uid}.csv"

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "data_source",
            "report_title",
            "particle_index",
            "class_name",
            "confidence",
            "x1",
            "y1",
            "x2",
            "y2",
            "bbox_area_px",
            "mask_area_px",
            "physical_area_um2",
            "equivalent_diameter_um",
        ]
    )
    src_label = "DEMO DATA" if data_mode.lower() == "demo" else "LIVE AI ANALYSIS"
    for p in particles:
        writer.writerow(
            [
                src_label,
                title,
                p.get("particle_index", ""),
                p.get("class_name", ""),
                p.get("confidence", ""),
                p.get("x1", ""),
                p.get("y1", ""),
                p.get("x2", ""),
                p.get("y2", ""),
                p.get("bbox_area_px", ""),
                p.get("mask_area_px", ""),
                p.get("physical_area_um2", ""),
                p.get("equivalent_diameter_um", ""),
            ]
        )
    content = buf.getvalue().encode("utf-8")
    csv_path.write_bytes(content)
    return str(csv_path), len(content)
